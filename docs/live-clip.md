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

1. **Listen.** The Mini takes 30 seconds of the live stream at a time
   (parliamentlive.tv; the live manifest honours `start`/`end`), 15 seconds
   behind live, at the lowest rendition. Whisper (`small.en`) transcribes it on
   the Mini's CPU, and the model loads once per run. No paid AI.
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
4. **Clip.** A turn on the issue gets a 30 to 60 second passage of whole
   sentences, by the reel's rule (`socialcut.reel_passage`, with the guard
   against passages that misrepresent the member).
   * **When.** The passage is cut 10 seconds after its last word, or at once
     when the Chair calls the next speaker.
   * **How.** Its window is fetched again at 1080p (8 seconds either side, or 45
     on a second try), transcribed, and cut on its first and last spoken words.
     Cutting runs alongside the listener, so listening never stops for a cut.
5. **On the site.** Each clip goes into the site's own private Blob store
   (`tools/live_publish.mjs`, beside the onside choices) as:
   * **Raw 1080p**: the cut exactly as broadcast, to edit or archive;
   * **16:9** 1080p, for X, YouTube, LinkedIn and Facebook;
   * **9:16** 1080x1920, for Reels, TikTok, Shorts and Stories;
   * **1:1** 1080x1080, for the Instagram and Facebook feed;
   * **4:5** 1080x1350, for the Instagram feed;
   * an **.srt** of captions;
   * the text for X (fitted to 280 characters) and for other posts.

   The social shapes letterbox the whole picture on black (never cropped), so
   they stay inside the trim-only terms. `livewatch.FORMATS` lists them.

   The page state is refreshed every 30 seconds, and at once when a new clip is
   ready. `partner_site/api/live.js` serves both behind the site's password.
   Clip files are too big for a function to answer with, so it sends the
   browser straight to the Blob store on a signed link good for one hour and
   for that one file.

   The page checks every 20 seconds and never redraws under a playing clip.
   It shows:
   * **The live picture.** It plays the Parliament stream in the page (the
     browser's own HLS, or hls.js). If that fails, or nothing plays within 12
     seconds, it falls back to Parliament TV's own player. Redraws never
     restart it.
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
   The X text is built on it, with a hashtag when the debate title is short
   (#AssistedDying). The suggestion stays on the staff page; the public text
   is only who spoke, their words, the link and the credit.

Nothing is posted by the monitor. The person who downloads a clip and posts it
is the approval.

## The footage terms

Chris chose "Post within the terms now" on 28 November 2026. Parliament's terms
(downloading and sharing terms and conditions) allow the footage only to make "a
fair and accurate report of parliamentary proceedings". So:

* **No money asks.** No donation or fundraising appeal with the clip (cl. 1.2).
  The texts the page offers never ask; `livewatch.post_problems` checks them.
* **Trim only.** Clause 2.1 allows no editing "except to select and reproduce
  excerpts". UK live clips are:
  * one continuous span;
  * the whole picture (the 9:16 is letterboxed, not cropped);
  * nothing burned in.

  Captions go as an .srt for the platform's own player, and the member's name
  goes in the post text. `edits: full` in `config/live-clip.yaml` switches on the
  evening reels' house style (crop, burned captions, name plate, logo). Only
  Chris can make that switch.
* **Source and context.** Every text links to the moment in the
  parliamentlive.tv recording and credits UK Parliament. No satire, and nothing
  out of context.
* **Platforms.** Clause 3.2 asks for written confirmation that a platform we do not
  control will take the clip down on request. Chris accepted that risk on
  28 November 2026. If Parliament asks for a clip to come down, take it down at once.

The terms line is repeated under the clips on the page.

## Running it

On the Mini, `jobs/live-clip.sh` runs on weekdays at 09:15 London, in its own lane.
* It exits at once unless `config/debate_watch.yaml` flags today
  (`tools/debate_watch.py add <date> "<title phrase>" --area N`).
* It takes the site's Blob key from the site's settings, with the Vercel token the
  deploy already uses (`~/runner/env`). No new key.
* It waits for the sitting to appear, then listens until 23:00 or until the stream
  has been silent for 12 minutes.

What it keeps:
* Clips on the site are deleted after 3 days (`site_days`; about 70 MB a clip
  in all its formats).
* Fetched footage on the Mini is deleted after 30 days (`keep_days`).
* Finished 1080p clips are kept in `data/live/<date>-<sitting>/final/`.

By hand, on the Mini:

    python3 tools/live_clip.py watch --term "Assisted Dying" --area 2 --minutes 30
    python3 tools/live_clip.py watch --event <guid> --venue "Westminster Hall" --area 2

## Not yet

* **Other parliaments.** The listener needs two things: a live stream that takes
  a time window, and a Chair who names speakers aloud.
  `config/clip-sources.yaml` holds each parliament's reuse terms. A parliament
  joins with its own section in `config/live-clip.yaml` and its own stream reader.
* **Not yet measured live.** This was built on 28 and 29 November 2026 (a weekend)
  from the archive's measured behaviour. The first flagged sitting is the first
  live test.
