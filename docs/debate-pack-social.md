# The social cut and the article: defaults for a debate

Set on the surrogacy debate (Westminster Hall, 7 September 2026) and adopted as the
defaults on 8 September. Anything here can be overridden per pack, but the tool and
the writer start from these.

## Order of work (rewritten 12 September 2026 after the Second Reading run)

The order matters: footage cut before the selector had chosen was cut twice on
11 September, and two sessions on one pack cost three hours. One pack, one
process (`.lock` in the pack folder; `PARL_FORCE_LOCK=1` only for a dead holder).

1. **During the debate** — `tools/live_debate.py --date D --find TERM --area N --dm`
   at lunchtime and again before the division: builds the pack from what Hansard
   has published so far (the stance read is cached per speaker) and DMs the
   WOBBLE / SLIP list — members whose words today contradict their last vote on
   the area. Goldman's 09:56 intervention would have been on the phone by 10:30.
2. **Pack** — `tools/debate_pack.py --date D --find TERM` once Hansard is complete
   (`pack.json` carries the day's divisions with the question put before each).
3. **Checklist from the vote** — when the debate ended in a division,
   `tools/debate_pack.py --pack F --apply --from-vote <division id>` fills ONSIDE
   from the lobbies (our side from `vote_tracker.yaml`, or `--our-side`). Members
   in both lobbies are left for a person. Fill by hand only when there was no vote.
4. **Selector** — `tools/pick_speeches.py --pack F --top 8 --write-sequence`:
   ranks every confirmed-onside speech for campaign value in batches of eight,
   verifies each passage verbatim, writes `selection.md` and the `sequence.md`
   the cutters read. The previous sequence is kept.
5. **Footage** — `tools/social_cut.py --pack F` (the reel, same evening), then
   `tools/speech_cut.py --pack F` (the full speeches, next morning is fine). Both
   begin with the clock self-check: the opener and the closer are probed and the
   offsets written to `pack.json`; a run stops if the two anchors drift apart by
   more than 20 seconds or either sits more than 45 seconds from Hansard's clock
   (Hansard's own times are ±30 s; on 11 Sept the opener read +27.7 s, the closer
   +10.5 s, and the windows absorb that). The two anchors come from ONE of Hansard's
   clocks where speeches.md records which (`· clock (timecode)` for a contribution's own
   Timecode, `· clock (printed)` for a printed Timestamp): on 17 Nov 2026 the timecodes ran
   4-27 s ahead of the footage and the printed quarter-hours 35-42 s behind, so a mixed pair
   drifted 73 s on a stream that kept time. Timecode pair first, then printed, then mixed
   (packs written before 22 Nov 2026 say only `· clock`). Hansard timecodes that are
   midnight placeholders, copied onto several items or out of order with the printed
   Timestamps are not clocks at all (`debatepack._trusted_clocks`). A speech interrupted by interventions is one clip.
6. **Report** — `tools/debate_report.py --pack F` (the vote is in, so no
   `--provisional`), then `--preview` to see the canvas alone.
7. **Publish** — `tools/debate_report.py --pack F --publish --with-clips`: puts the
   reel, clips, subtitles and logs on Drive ("Debate footage / <date> <title>" in the
   Automated Briefs shared drive) and posts the canvas to #campaigns-en-gb with the
   Drive link and a Best speeches section. Slack carries the link, never the bytes.
8. **Afterwards** — add the division to `config/vote_tracker.yaml` and sign it off;
   Monday's run ledgers the voters, writes the tracker's stance for both lobbies
   (`tracker:signed`, which outranks the model), records who was present but did
   not vote, and refreshes the 5CA.

## The standing evening task (12 September 2026; flagged days only from 14 September)

The scheduled task `tia-second-reading-debate-pack` (renamed "Debate day") fires
every weekday at 18:30 London and begins by reading `config/debate_watch.yaml`:
the days a person has flagged for a pack, each with the House, a phrase the
Hansard title contains, the 5CA area and a note. No watch today, and the task
ends at once: no Hansard, no store, no cost. (Christopher, 14 Sept: "I'm not sure
we need the daily pulls unless we flag something coming up in the week we want
a pack on.") On a flagged day it runs `tools/debate_today.py` to confirm Hansard
has the debate (the KEY DEBATE line also carries the areas earned and the clock
of the last contribution published, so a Bill day still being published is
visible), then the order of work above through the footage, with the report's
approval DM and a closing DM. It never publishes and never touches Drive.

Flagging: `python3 tools/debate_watch.py suggest` reads the week-ahead and prints
the debates on our ground as ready-made `add` commands; `add <date> "<phrase>"
--house --area --note` flags one; `list`, `today`, `remove`. Monday's edition is
the natural moment to flag the week.

Since 17 September 2026 the flag also arrives without a person, three ways, and
the note on each watch says which (`source: hand | auto | bill | same-day`):

1. **Monday's run** calls `suggest --write`: every week-ahead item on our ground
   whose category is debate-shaped (`AUTO_CATEGORIES` in `src/debatewatch.py`:
   debates, legislation, Westminster Hall, PMBs, motions, Lords short debates
   and SIs, committee oral evidence) is flagged; oral questions, statements and
   urgent questions are printed for the eye but not flagged, because an evening
   run on a statement only DMs "looks small". A bill committee's sitting has an
   empty description in the week-ahead and the bill's name on the committee;
   `suggest` reads it from there. The workflow commits `config/debate_watch.yaml`
   and the evening task pulls before it reads.
2. **A bill's stage sittings**: `add-bill <bills-api id> --area N --note "..."`
   writes one watch per future sitting from the Bills API, in the right House,
   and committee sittings carry `min_speakers: 8` (a committee seats about
   seventeen; 12 and 13 spoke at the Immigration and Asylum Bill's evidence
   sittings). The evening task reads "| min N" on the WATCH line in place of its
   fifteen-speaker floor. `refresh` re-expands every flagged bill and runs
   inside Monday's `suggest --write`, so a sitting booked later still gets its
   watch. The Bills API listed the Immigration and Asylum Bill's committee to
   3 November when the week-ahead showed it only to 15 October.
3. **The same-day net**, the scheduled task `debate-day-net` at 16:45 on weekdays:
   `net` runs `debate_today`'s title gate over both Houses and flags any debate
   Hansard already shows with eight or more speakers that no watch covers, so
   an urgent question that grew or a statement that became a debate is packed
   at 18:30. It costs one Hansard sections read a day plus one fetch per
   candidate; it commits the watch file and DMs one line only when it flags.

**Every flagged sitting gets a pack on the Mini** (17 December 2026, Chris's Asana task "Extend debate packs and
clips to committee sessions, Westminster Hall and other non-chamber business"). `tools/pack_watches.py`
(`src/packwatch.py`) runs inside `jobs/day-sweep.sh`, morning and evening, over the last three weeks of
watches, with no paid AI (`--no-read`):

- a committee's **oral evidence** (house Joint, or a note naming "Oral evidence") gets an evidence pack
  (`src/evidencepack.py`; by hand: `tools/evidence_pack.py --date D --committee "<name>"`) once its transcript
  is out on committees-api.parliament.uk, a day to three weeks later. Sessions sharing one transcript make one
  pack; each speaker's turns are placed on the Parliament TV recording by words, so times are approximate;
  quotes come from both sides; only parliamentarians get ONSIDE lines;
- anything else is looked up in Hansard's sections for its House and built by `tools/debate_pack.py` once it
  has the watch's floor of speakers: `min_speakers` if set, 4 for Westminster Hall, statements and urgent
  questions, else 6. A pack from the last two days is built again so Hansard's later tranches fill it in.

Monday's pass now flags statements, ministerial statements, urgent questions and Lords questions for short
debate on our ground too. Coming up shows committee evidence sessions (not private meetings).

 an automatic pass never rewrites a hand
watch's note or area, and a hand `add` over an automatic watch does.

The lunchtime wobble read is a hand step on a flagged day: `python3
tools/live_debate.py --date D --find "<phrase>" --house H --area A --dm` at
13:30 or so, when Hansard has the morning. (A 13:30 task existed for a day, 13
September; it was removed with the move to flagged days. Recreate it from the
evening task's prompt if a week has several flagged days.)

Trim fallbacks (13 September): when Hansard's first 25 words were not spoken
(`late_head`) or its last 25 were tidied in (`late_tail`), the anchor slides
through the text until a block is heard and the cut stops at the pause where the
Speaker called the next member. The report line says "start from Hansard word N"
or "end at Hansard word -N" when either fired.

## Re-cutting one speaker (12 September 2026)

`tools/speech_cut.py --pack F --only "Name"` re-cuts one speaker and leaves the
rest alone: the clip keeps the number it has in the sequence run (`number_from`),
a window cached for a different span is fetched again along with the part's
transcript (Bradley's merged 16-minute clip was first captioned against the
162-second transcript left under the same tag, and stopped at 2:42), and only
that speaker's lines in `speeches-cut.md` are rewritten. Then
`tools/drive_pack.py --pack F --prune`: a same-name file at a new size is
replaced, and clips the cutters named that the pack no longer has go to Drive's
bin (30 days). Files a person put in the folder are never touched. `--dry-run`
first shows every upload, replacement and bin. The 4:5 social variants keep the
numbers they were cut with.

## What the vote feeds (added 12 September 2026)

Everything below runs from the ledger once the division is signed off, so the
sign-off is the one hand step that unlocks the rest.

* **`tracker:signed` stances.** `src/trackerledger.apply_signed_stances` writes
  ±2 for both lobbies of every signed-off tracker division and outranks the model:
  on 12 September it corrected 68 refs, including nine June 2025 report-stage
  refs the model had scored 0 and the 2306 misread. A human sign-off is the
  vote record's direction; the model never overrides it.
* **Both lobbies = abstention.** A member in both lobbies gets one `:both` event
  and stance 0, never a flip (Snell, 11 September).
* **Present but did not vote.** For each Commons division on the tracker,
  `record_absences` looks at the day's other divisions (archived by
  `archive_same_day_divisions`) and writes a `:absent` event for anyone who voted
  that day but not on ours. Tellers count as voted (`voted_in`). On 2428 that left
  two true absentees, Onn and Stewart, not the tellers.
* **WAVERING** (`stance.wavering`): flagged when a member backed our side in at
  least two votes on the area (safeguard amendments included) or shows two of
  {good votes, majority under 5,000, recent words not hostile}. Measured on the
  Second Reading: the safeguards-two-plus list moved or stayed away at 24 per
  cent against a 16 per cent base; majority alone predicted nothing.
* **TARGETED** (`stance.campaign_targets`): a regex over `campaign_performance`
  names ("Tell <Name>: …", "Urge <Name> to …") matched to the members cache.
  `tools/campaign_targets.py --area N` prints the 20 targets against their column
  today. The campaign log is refreshed by hand (Max in #campaigns-en-gb, or the
  Looker export through `tools/load_looker_campaigns.py`); weekly is enough.
* **Caps.** `config/stance_overrides.yaml` `caps:` with `when_any`/`unless_any`:
  nobody who voted for the Bill at Second or Third Reading can sit at ++ (21
  members capped at +).
* **The sheet.** `tools/make_5ca_web.py` puts W / T / ± chips beside the name and
  a "Wavering" toggle on the internal build. The partner build carries neither
  the tiers nor the flags: our targets and our read of who might move are ours.
* **Between votes.** `tools/since_last_vote.py --area N [--since D] --write`
  lists the other side's members whose words since their last vote lean our way,
  and ours who have drifted. Areas are matched as a JSON list, never as a
  substring (area 2 is not area 12).
* **Between votes, new countries** (11 October 2026). `tools/country_since_vote.py
  --cc nl|ch|at|fr|be [--area N] [--since D] [--write]`: per area, each member's last
  recorded vote on it and what they have said on it since, with excerpts. Unlike the
  UK command it never infers drift from scores: drift is NAMED only where the vote's
  reading is CONFIRMED (`config/<cc>_stance.yaml`) and a person or the free session
  judge has read the words since (`--queue-out` writes the template, keyed by area,
  member and the latest speech's date, so a new speech makes a read stale; `--reads`
  loads it; `read_by` must name the reader). Voted against us and read "with" or
  "unclear": DRIFTING OUR WAY; voted with us and read "against": DRIFTING AWAY. Until
  then every row is "awaiting sign-off", ranked by recency and volume. A group's vote
  (X5: NL shows of hands, every Austrian vote) never names drift and is never queued.
  `tools/member_profiles.py <cc> --since-vote` adds the same rows to each profile.

## sequence.md

```
# Sequence: surrogacy, 7 Sept

## Shivani Raja MP
party: Conservative · Leicester East
crop: centre
> A child cannot consent to a surrogacy arrangement. They cannot understand the
> promises adults have made.
```

* The order in the file is the order in the cut. The campaigner chooses it; the
  tool never reorders. On 8 Sept the order was: the strongest short line first
  (Raja), the front bench second (Shastri-Hurst), the sharpest image third
  (Hinder), then the rest.
* The passage is the words as SPOKEN. Start with Hansard if that is what you have;
  the report shows what was heard, and the passage is corrected to it.
* `crop:` is `left`, `centre`, `right`, or the speaker's horizontal centre in pixels
  of the 1920-wide frame. Speakers in Westminster Hall are usually a little left of
  centre; check the contact sheet.
* Six excerpts of 6-16 seconds make about 55 seconds. No CitizenGO intro or end card:
  parliament videos never carry one (Christopher, 7 October 2026).

## What the tool does, and why

* **1080p from the archive, one window per excerpt.** The live stream's window
  parameters are ignored by the archive, and the archive's clock is not the live
  stream's, so each window is pulled by offset with a margin, transcribed, and the
  passage found by its words. Never trust an offset you have not heard.
* **Word-exact cuts.** Hard in on the first word (cutting in the gap before it, or a
  hair early), a 0.55s tail after the last. If Hansard's text differs from the
  audio, the audio wins: Hansard tidies grammar ("that ban" became "such a ban";
  "his or herself" became "themselves"; a whole clause was added to Rebecca Smith).
* **Vertical is a full-height 9:16 crop**, placed per speaker, not a blurred
  letterbox: the speaker fills the frame. The landscape master is kept alongside.
* **Captions are the spoken words** in clean white Roboto with a thin black outline,
  no box and no shadow (chosen by Christopher from eight mock-ups, 7 October 2026), one or two
  lines of at most 30 characters and at most four words a line on the vertical (ten on
  the landscape speech cuts, five on 4:5),
  never crossing a sentence, every card centred on the same point (540, 1600) so
  the text never moves. Hansard wording belongs in the article; a caption that
  differs from the audio reads as a misquote.
* **Name plates** for the first 5.2 seconds of each excerpt: name in bold on
  CitizenGO Brand Blue `#4285F4`, party and seat on a Dark Gray `#52575C` strip
  (was ink `#202124` until 7 October 2026), bottom-left above the captions. White
  CitizenGO logo top-left. Font Roboto, the brand face, when `docs/fonts/Roboto-*.ttf`
  is present; Helvetica Neue otherwise.
* **Contact sheet and report** so the crop and the words are checked by eye before
  anything is posted.
* Footage is Parliament's, under the Parliamentary Recording Unit's terms, which
  restrict campaign use. That is the campaigner's call, recorded in the pack README.

## The article

Modelled on Right To Life UK's debate reports, openly from our perspective. See
`docs/debate-article-brief.md`. Defaults: about 800 words, continuous prose with no
subheadings, no organisation quote unless asked, every quotation in Hansard wording,
every speaker's name linked to their Hansard contribution, one paragraph for the
other side and one for the Government's line.

## Caption sync: fixed (10 Sept 2026)

Alexandra flagged on the published cut that "the audio doesn't sync up". It was never
audio against video -- both streams start at 0.000, the parts agree within 20ms, and the
accumulated delta over the whole cut is 0.000s. It was the captions, and it took four
attempts because the first three all solved the wrong problem:

1. **Spreading cards by token fraction** assumes an even speaking pace. Worst card 0.99s
   out, at a speaker's pause.
2. **Aligning each card independently** mistimed short fragments: one Yemm card 0.61s
   early and the next 0.61s late -- a boundary in the wrong place, not a drift.
3. **Consuming the words sequentially** is exactly right, and changed nothing, because
   the words being consumed came from the WINDOW's transcript rebased by the cut start.
4. **Timing against the PART's own transcript** fixed it. Two transcriptions of the same
   audio place words differently -- 0.51s and 0.71s apart on Yemm's cards -- and the part
   is what a viewer watches, so the part is the authority. One short transcription per
   part, a few seconds of CPU.

Worst card now 0.10s, which is the deliberate lead-in that puts a caption up just before
the words. Measured per part, never across the whole cut: "carrying a baby is" occurs
twice in Jim Shannon's passage and fooled a whole-cut measurement into reporting the sign
and size of the error wrongly.

## Sequencing trap: git pull comes BEFORE the store pull (9 Sept 2026)

`tools/db_state.py --pull` verifies the downloaded asset against the sidecar COMMITTED
IN THE REPO. So a job that pulls the store without pulling git first compares CI's new
asset against its own stale sidecar and reports "SHA MISMATCH ... the release asset and
the committed sidecar have diverged" -- which sounds like corruption and is not: the
guard is working and the repo is fine.

It happened on 9 Sept: a scoring job pulled the store while its checkout predated CI's
member-profiles sidecar commit. Two lessons, both cheap:

1. **`git pull` first, then `db_state.py --pull`.**
2. **A failed store pull must ABORT the job.** That run carried on and scored 3,700 refs
   into a local store that lacked CI's member-profiles work, so neither copy could
   simply overwrite the other. Recovering it meant capturing the stance rows, taking
   CI's store, and re-applying them -- survivable only because the stance table is keyed
   by ref and `INSERT OR REPLACE` is idempotent.


## Sweeping: sitting days, not weeks (9 Sept 2026)

Christopher asked whether to sweep on days with activity on our issues, or to sweep only
what is new. Sweeping "on days with activity" is circular -- you cannot know a debate
touched our ground until you have swept it. What is free to know is whether the House sat.

So the unit is the SITTING DAY, swept once, ever:

* `src/daysweep.py` + `tools/day_sweep.py`. `sweep_log` records one row per source, day
  and House, including that a recess day was checked and the House did not sit, so it is
  never checked again. About 150 sitting days a year at 55 free searches each.
* `sectionsforday.json` is the sitting test: empty for a Saturday, sections for a sitting
  day. There is no sitting-dates endpoint (404 as at 2026-09-09), and `lastsittingdate`
  gives only the most recent. An API failure is recorded as UNKNOWN, never as a recess:
  burying a day as "did not sit" would lose it for ever.
* A day within two days of today is looked at again, because Hansard publishes hours
  after the House rises and revises text afterwards.
* One search pass covers BOTH Houses -- Hansard's contribution search is not
  house-scoped -- so the watermark holds a row per House but the terms are paid for once.
* **One pass, two purposes.** The contributions fetched to decide whether a debate is
  worth a pack are exactly the rows the ledger wants; they used to be fetched twice.
* The weekly pass in run_weekly is now a REPAIR pass and skips days the daily sweep
  already covered. It stays because a day the daily job missed -- runner down, a term
  refused, text revised late -- would otherwise be lost, and record_event upserts, so
  repeating a day costs only the search.

**What deliberately did NOT move.** Written questions are answered days or weeks after
they are asked, and Early Day Motion signatures accrue for weeks. Those genuinely change
after the fact, so a once-only day sweep would freeze them wrong; they stay on the
weekly rolling window.

## Footage without the Mac (10 Sept 2026)

The reel pipeline no longer downloads the sitting. Two steps, both cheap:

1. **Locate.** Hansard already says when each member was on their feet, so the search is
   bounded to their own speech. That span is fetched at 180p -- a few MB -- transcribed,
   and the passage aligned inside it. If `clips/whole-debate.words.json` happens to exist
   the answer is free and this is skipped.
2. **Fetch.** Only the passage is pulled at 1080p, by HLS segment: about 7 MB and two
   seconds. `vod-idx.ism/.mp4` is 403 and `?t=` clipping answers 206 but is ignored, so
   segments are the only route -- and they are plain sequential HTTPS with no auth.

Measured on two speakers with NO whole-debate transcript: 76 MB fetched and 62 seconds
end to end, against 515 MB and about an hour before. That is what makes the whole
pipeline runnable on a CI runner rather than a laptop.

**EVERY span must be searched, longest first.** Jonathan Hinder spoke twice on 7 Sept and
the passage wanted was in his second, shorter contribution; a longest-span-only search
reported words he plainly said as "not heard". The union first-to-last is not used
either: a member who intervenes early and speaks late would span an hour and a half.

yt-dlp is now needed only to resolve a manifest for a pack that has none; `pack.json`
already carries it, and no fetching uses yt-dlp at all.

## Full speeches in 16:9 (added 11 September 2026)

`tools/speech_cut.py --pack F` cuts every onside speaker's full speech as a
1920x1080 clip alongside the vertical reel: `clips/final/speech-NN-<name>-<time>.mp4`
(subtitled, name plate, logo), `-clean.mp4` (no burn-in) and a `.srt`, with
`speeches-cut.md` in the pack saying what was cut and how well the trim anchored.

* Footage is the speaker's own Hansard span fetched by HLS segment at 1080p with 25
  seconds either side. Never the whole sitting.
* The trim is word-exact: the speech's first and last twenty-five Hansard words are
  each located in the window's transcript. Hansard timestamps alone are a minute out
  either way, which is why the old `--download` clips began mid-sentence of the
  previous speaker. If an end cannot be placed, the Hansard time is used and
  `speeches-cut.md` says so.
* Contributions under 120 words are interventions, not speeches, and are skipped.
* Captions are the Hansard text in 44-character cards timed against the part's own
  transcript (`card_times`), so a misheard word never reaches the screen but the
  timing is what was spoken. The reel's captions stay spoken-word, because a 45-second
  passage is checked by ear; a ten-minute speech is not.
* By default it cuts the speakers named in `sequence.md` (the ones judged worth a
  reel); `--all` cuts every onside speaker, `--only "Name"` one. Before the checklist
  is confirmed the pass read stands in, as for `--draft` and `--provisional`;
  `--confirmed-only` ignores it.

## When the House divided, the vote fills the checklist (11 September 2026)

The Second Reading of the Terminally Ill Adults (End of Life) Bill was negatived 270-286
(Commons Votes division 2428; Hansard numbers it 75). Every one of the 75 speakers voted, so
ONSIDE was filled from the division record rather than read from their words: a No vote on
"That the Bill now be read a Second time" is a vote against the Bill, so No = yes, Aye = no,
and each checklist block carries a `- vote:` line saying which. The pass had misread two No
voters as "against us" (Simon Hoare's devil's-advocate intervention, Sir Edward Leigh's
rhetorical concession) and nine as neutral. The division is the House's own record and
settles the question the checklist asks; it does not replace the campaigner's reading of a
debate with no vote. `divisions()` now puts the result at the head of roundup.md and into
the report writer's input, so a report can no longer describe a decided debate as ongoing.

Two traps found the same evening. The reel draft's `limit` of eight silently dropped fourteen
other cuttable speakers (the strongest speech among them); they are now listed at the foot
with their passage. The writer's brief, ranked by longest single contribution, dropped a
sponsor interrupted 37 times and the Minister, so the report said no Minister had replied;
the opener and anyone attributed by office are now always in, and the rest rank by all their
words. MAX_TOKENS 8000 was hit (the writer's thinking counts against it) and the transport's
120s timeout then fired; both scale now. And: one pack, one session. Two sessions rendering
the same pack from different sequence.md files race on identical output paths in clips/final.

## Choosing the speeches (added 11 September 2026)

`tools/pick_speeches.py --pack F --top 8 --write-sequence` ranks every confirmed-onside
member who made a speech (250 words or more) with one model call — one clear argument,
emotional force, a standalone 30-60 second passage in their own words, a distinct angle,
the speaker's standing — verifies each proposed passage verbatim against the member's
words, and writes `selection.md`/`selection.json` and a `sequence.md` for the top N (the
previous sequence is kept as `sequence-previous.md`). Onside is still the checklist's
decision; the judge only orders it. `debate_report.py --publish --with-clips` then adds
a "Best speeches" section to the canvas and uploads the reel and the chosen full-speech
clips into the thread (the Slack app needs the `files:write` scope for that).

## New countries (10 October 2026)

`tools/country_debate_pack.py` (src/country_debatepack.py) builds a pack for one
upcoming or recent debate in any of the 26 new countries with a store (the fifteen
own editions and the eleven collected Latam countries). Manual, like the UK and
German packs; no scheduled job, no network, no AI call.

    python3 tools/country_debate_pack.py --country pl --date 2026-10-15 --list
    python3 tools/country_debate_pack.py --country pl --date 2026-10-15 --item 10/2110 --speakers "Name; Name"
    python3 tools/country_debate_pack.py --pack data/packs/pl-2026-10-15-<slug> --onside

On Drive (11 October 2026): a pack committed to the repo and not built with
`--sample` is uploaded by the Sunday editions-session-judge job to
`Country editions/<Country>/Debate packs/<date> <title>/` in the Automated
Briefs shared drive (`tools/country_drive.py`; unchanged files are skipped).

The pack (`data/packs/<cc>-<date>-<slug>/`) is written for campaigners in the
country's language (`src/debatepack_i18n.py`: Spanish, Italian, French, German,
Dutch, Polish, Portuguese, Croatian, Slovak, Hungarian; the frame only, titles and
positions verbatim), as the German briefs are in German; the README is English.
It holds the item and its bill (the edition's classification, never a raw keyword
hit), the agenda slot (`country_agenda` by bill key once the country's weekly step has
read it, the adapter's own week ahead for Croatia, otherwise "not collected"), every recorded vote on the bill with the split by group, the latest
votes on the same areas, likely speakers (named with `--speakers`: no new
country's source publishes a list ahead), the members who broke with their group
(arithmetic, not a stance), every member's record with a link to
`profiles/<cc>/` when the member-profiles step has written one, and the
checklist: the campaigner's tasks before the debate, then one `ONSIDE:` line per
group and per member to watch (yes and no are read in every pack language).

**Placements come only from CONFIRMED readings** in `config/<cc>_stance.yaml`
(src/country5ca.build_rows). With none confirmed, as on 10 October, every pack
says "awaiting sign-off" in its own language and places nobody; a draft with
proposed values places nobody either. Party-group countries (Austria, Portugal,
the Netherlands' show of hands) mark DERIVED member rows with `*` (X5).

Samples (SAMPLE, nothing confirmed), from the Italian scoping archive replayed
offline: `data/packs/it-2026-10-14-disposizioni-in-materia-di-morte-volontaria/`
(the Senate's assisted-dying bill, 19/S.104: 189 senators' positions on its
June vote, group splits, two named speakers), and
`data/packs/it-2026-10-30-modifiche-al-codice-penale-e-altre-disposizi/` (an
upcoming debate: the Camera's religious-fundamentalism bill, 19/C.2562, on the
Camera's calendar for 30 October, read live by `tools/country_agenda.py` into a
scratch copy; no Camera vote on it yet). Tested against scratch confirmations
too: confirming the S.104 vote placed 88 senators ++ and 59 -- on area 2, and
nothing else changed.

### Debate today and the live read, new countries (10 October 2026)

`tools/country_debate_today.py` and `tools/country_live_debate.py`
(src/country_live.py) are the new countries' `debate_today` and `live_debate`.
Manual commands; the only scheduled use is a step in the existing 16:45 net task
(`ops/scheduled-tasks/debate-day-net.md`), no new job.

    python3 tools/country_debate_today.py --list            # which countries qualify, and why not
    python3 tools/country_debate_today.py nl                # today's key debate on our ground
    python3 tools/country_debate_today.py --all --quiet     # all six (the net task's step)
    python3 tools/country_live_debate.py nl --debate <id>   # words next to votes
    python3 tools/country_live_debate.py nl --debate <id> --queue-out /tmp/reads.yaml
    python3 tools/country_live_debate.py nl --debate <id> --reads /tmp/reads.yaml --dm

**Which countries qualify.** Only those whose chamber collector reads speeches
from a source that publishes them the same day, measured on the live sources on
10 October 2026:

| Country | Source | Measured delay | Qualifies |
|---|---|---|---|
| NL | Handelingen (open data `Verslag`) | first provisional report 2.5 to 3 h after the sitting opens, re-issued 8 to 15 times through the day (eight plenary days, 23 Sep to 8 Oct) | yes, during the debate |
| CH | Amtliches Bulletin (OData `Transcript`) | "during the sitting" by the Parliament's own account; `Modified` is overwritten by later corrections, so not measurable from outside a session | yes; confirm on the Wintersession's first day |
| FR | compte rendu (open data XML, per sitting) | each sitting's record the same night (9 Oct's two sittings generated by 00:13 and 01:00) | yes, after each sitting |
| BE | Integraal Verslag (lachambre.be) | the Thursday plenary's record the same evening (8 Oct stamped 18:54, 1 Oct 19:05, 24 Sep 18:24; 17 Sep reissued 23 Sep) | yes, after the plenary |
| AT | provisional protocol, speech by speech | the next day or later (NR 28 Sep: sampled speeches all stamped 29 Sep; BR 8 Oct: two of six sampled still unpublished on 10 Oct) | no |
| PL, BR, PT | questions only | no speech source | no |
| US (23 Oct 2026) | the Clerk's House Floor Proceedings, clerk.house.gov/floor/<YYYYMMDD>.xml (src/us_live.py) | kept during the sitting, each action within minutes; the record of business and movers, not the words | yes, read for the previous weekday |
| AU (23 Oct 2026) | Votes and Proceedings proof via HouseLive, live.reps.gov.au/docs/vp/<date> (src/au_live.py) | the evening of the sitting in Canberra, before the 16:45 London read; hour to confirm on 26 Oct | yes, after the sitting; the Senate (aph.gov.au, 403) not read |
| MX (23 Oct 2026) | none reachable | both chambers' hosts refuse the UK | no |
| BR Senate (29 Oct 2026) | shorthand notes, legis.senado.leg.br/dadosabertos/taquigrafia/notas/sessao/<id> (and /reuniao/<id> for committees; sittings from /plenario/agenda/dia/<YYYYMMDD>.json), in 4-minute quartos with a stage (etapa) and each speaker's bloc, party and state (src/br_live.py) | **not yet measured**: 28 Oct's sitting (16:24 to 18:52 Brasília) was complete, 37 quartos all etapa 3, by the next afternoon; the Senate did not sit on 29 Oct. Measure at the next sitting | yes, read for the previous weekday; each passage carries its time and stage, and one not at etapa 3 is printed NOT YET REVISED; the Câmara (summaries days later) stays out |
| IT, ES, HR, SK, HU, Latam | no speech collector | | no |

**More countries (21 October 2026, UK-parity package 10).** Re-measured on the
evening of Wednesday 21 October 2026, a sitting day, by asking each source for
that day's record between 23:35 and 00:00 London time. Two more qualify:

| Country | Source | Measured on 21 Oct 2026 | Qualifies |
|---|---|---|---|
| IE | the Dáil and Seanad record file on data.oireachtas.ie (src/ie_live.py; the weekly reads the same through the API, tools/ie_debates.py) | the day's Dáil record online with 320 speeches, Last-Modified 19:56 Irish time, last recordedTime 16:50: unrevised, about 3 h behind, re-issued through the day; 20 Oct's revised at 14:30 the next day | yes, during the day (feed only: no live read, as src/country5ca.py has no Irish spec) |
| IT | Camera stenografico (tools/it_chamber.py) | sitting 730 (09:35 to 20:20) complete, 442 turns, by 00:44 Rome time; 19 and 20 Oct too. Parts during the sitting not yet measured | yes, after the sitting |
| PL | Sejm API transcripts | 20 Oct's 353 statements listed; none of 21 Oct's by 00:45 Warsaw time | no |
| EU | EP Open Data speeches | 19 and 20 Oct there, none of 21 Oct by 00:47 Brussels time; the CRE verbatim pages answer an AWS WAF challenge (not worked around) | no |
| DE | DIP Plenarprotokolle | the next morning at the earliest (14 Oct's PDF stamped 15 Oct 06:22; 15 and 16 Oct's on the 20th and 19th); no sitting this week | no |
| CA | Commons Hansard XML | the edited Debates, the next day; the same-day "blues" are not published on any public route (ourcommons.ca also answered this laptop 403) | no |
| PT | Diário da Assembleia | about three weeks behind | no |
| AT | provisional protocol | unchanged (the Nationalrat did not sit this week) | no |

**Canada on its Senate (22 October 2026, branch `ca-live`).** Re-measured on
the evening of Wednesday 21 October 2026 (20:00 to 21:30 Ottawa time), every
route asked through src/robots_guard:

| Source | Measured | Same day? |
|---|---|---|
| Journals of the Senate, unrevised (sencanada.ca) | issue 94, 21 Oct, linked from the index by 20:06 Ottawa time; the Senate rose at 15:25. Every item of business, whether debated, the senators who moved in it, every question put and division. Not the words | yes, the same evening |
| Debates of the Senate (sencanada.ca) | 21 Oct's not in the index at 21:30 Ottawa time; 20 Oct's was | no; read instead of the Journals once out |
| House Hansard XML, Journals, Status of House Business (www.ourcommons.ca, www.parl.ca) | 403 from the Azure Application Gateway to the laptop and the Mini alike since 21 Oct, robots.txt included; the "blues" are never public | no |
| ParlVu captions (parlvu.parl.gc.ca) | robots.txt `Disallow: /` | not read |
| openparliament.ca | a mirror of the edited Hansard; its API's robots.txt disallows us | no |

So Canada qualifies on the Senate alone, through `src/ca_live.py`: the day's
Debates when they are out, else the Journals (each item of business on our
ground that was debated or moved, its non-procedural movers as the named
speakers: a floor, not every speaker). The Senate sits after the 16:45 London
read (11:45 in Ottawa), so `--all` reads Canada for the previous weekday
(`country_live.read_date`); `--date` reads any day by hand. No live read:
src/country5ca.py has no Canadian spec. A House debate never reaches the feed.

Italy's walk (tools/it_chamber.walk_start) used to need a recorded vote in the
window, and dati.camera.it lists votes days late, so an empty scratch store
found no sitting at all: it now starts from the newest voted sitting in the
three weeks before the window and steps forward to the empty pages. The 16:45
read sees Italy's sitting only once it has ended (as France's); read the day
again in the evening with `--date`.

**How the day is read.** The country's own collector (`tools/<cc>_chamber.py`)
fetches and parses, unchanged, into a throwaway in-memory store with the real
store attached read-only: nothing is written to `data/parl-monitor.db`, so both
commands are safe while a Mini job holds the store. Speeches are the
collector's: matched on their own words, chair never kept. `debate_today`
adds the day's agenda points on our ground (`country_agenda`, NL, CH, FR, AT
and others; none for BE) and links a debate to its point by a printed
reference or the point's words. Its last line is `KEY DEBATE: <cc> | ...`
(five speakers on our ground, or two on a watched agenda point) or
`KEY DEBATE: <cc> | none`.

**Before sign-off the live read names no contradiction.** It lists each
member who spoke on our ground, their words (verbatim excerpt) and their latest
recorded votes on the debate's areas, each marked "awaiting sign-off", under
the heading AWAITING SIGN-OFF. A WOBBLE or SLIP is named only when the vote's
reading is CONFIRMED in `config/<cc>_stance.yaml` AND the member's words have
been read (with / against / unclear) in a reads file, filled by a person or
the free session judge (`--queue-out`, then `--reads`); no API call reads
words. A vote derived from a group's show of hands (X5, the Netherlands) is
shown with `*` and never names a contradiction. Members are matched by the
source's member id (CH, FR), else by name (a surname alone only when unique,
or unique in the printed party).

## Speech clips, new countries (11 October 2026)

`tools/country_clips.py` (src/country_clips.py) is `pick_speeches.py`, `social_cut.py`
and `speech_cut.py` for the countries whose speeches we store (`<cc>_speeches`, from
src/chamber_store.py) and whose parliament's video can be fetched and lined up with
them. Manual, like the UK's; no job; it never posts, uploads or sends anything.

    python3 tools/country_clips.py sources
    python3 tools/country_clips.py pick ch --since 2026-09-08 --until 2026-09-26 --find "Selbstbestimmung" --top 6
    python3 tools/country_clips.py pick at --date 2026-09-23 --live          # the day read from the source
    python3 tools/country_clips.py cut --pack data/clips/<folder> --locate-only
    python3 tools/country_clips.py cut --pack data/clips/<folder>
    python3 tools/country_clips.py moments nl --pack data/clips/<folder>     # where on Debat Direct
    python3 tools/country_clips.py cut --pack data/clips/<folder> --only "Name" --video speech.mp4
    python3 tools/country_clips.py purge

**Per country** (config/clip-sources.yaml holds the source, the terms, the credit and the status):

| Country | Status | Video and how its times are found | Terms in one line |
|---|---|---|---|
| CH | open | each Bulletin speech's own MP4 (`simvid_1.mp4?externalid=<ID>`) | non-commercial, credit (c) ParlCH, no added graphics that change the meaning: no logo |
| AT | open | the Mediathek's own per-speech download, found by the protocol number in our speech_id | political reporting and education only, credit (c) Parlamentsdirektion, no advertising |
| NL | manual | Debat Direct's speaker events give the second; the archive answers us with a placeholder, so a person downloads the speech and passes `--video` | freedom of expression allowed; visible credit, copyright line, link to terms, edit noted; no member recruitment; source destroyed within a month |
| FR | allowed (agreement recorded), trim-only | the compte rendu's `stime` per paragraph into the sitting's MP4 (byte ranges) | written agreement of 12 October 2026 (Cellule GILDA, Fabien Chauvineau): clips allowed if not distorted or modified; credit « Archives audiovisuelles de l'Assemblée nationale » on screen and in the post; the tool cuts trim-only (below) |
| BE | needs agreement | the Chamber's event table of speaker turns into the plenary MP4 | speeches free, the commissioned recordings need authorisation: refuses until `be.agreement` is set |
| BR, PL, IT, ES | not built | no speeches stored (and PL, IT, ES terms unclear) | see each scope doc |

**France, trim-only (13 October 2026).** `config/clip-sources.yaml` fr: `status: allowed`,
`agreement:` (date 2026-10-12, grantor, conditions; the cut refuses if any of the three is
missing), `edits: trim-only`, credit and post credit exactly "Archives audiovisuelles de
l'Assemblée nationale", `logo: false`. What the tool enforces for a trim-only country
(`src/country_clips.py`, `check_trim_only_cmd`, `check_trim_only_ass`, refusing with
`ClipRefused`): every ffmpeg command may use only scale, pad, format, fps, setsar and ass
(no setpts or atempo, so no speed change; no crop; no overlay, drawtext or reverse); one
input only (no logo, no second clip); no concat, so no reel; the 9:16 version is the whole
picture letterboxed, not a crop; the subtitles carry only the captions and the credit,
exactly as recorded (no name plate); the passage must be heard at a word match of 0.75 or
better before it is cut. What it cannot enforce, written into the pack README and
`clips.md`: nobody edits the files afterwards, and the captions (the compte rendu's words
for the passage) are checked against the audio before use; the speaker's name goes in the
post text, not on the picture. Clips remain files for Chris; nothing is posted.

**Pick** ranks by rule, with no AI call (the UK's `pick_speeches.py` asks a model): tier 1
before tier 2, more taxonomy terms matched, a member before a minister, enough words; each
speech gets a passage of whole sentences grown to about 45 seconds around the sentence with
the most matched terms, never ending on a question. On our ground is not a stance: nothing
is confirmed for the new countries, so `sequence.md` is PROVISIONAL and the person keeps
only the speakers the campaign may show. `sequence.md` is the UK shape plus a `speech:`
line (the stored speech id), which the cut needs.

**Cut** fetches only the speech's span (ffmpeg byte ranges or the speech's own file),
transcribes it with Whisper in the country's language (`small`, multilingual; Swiss and
Belgian speeches are detected), finds the passage on accent-folded words, cuts word-exact,
and renders `final/<cc>-NN-<name>-vertical.mp4` and `-landscape.mp4` with `.srt`, the UK's
captions and name plate, the CitizenGO logo where the terms allow it, and the source credit
small in the top right of every frame; a vertical reel when there is more than one clip
(trim-only countries, France: no name plate, no logo, no crop and no reel, above).
`clips.md` says what was heard and how well it matched; `README.md` carries the credit for
the post text. Fetched footage in `windows/` is deleted after 30 days (the Dutch licence's
rule, applied everywhere).

**Not yet run end to end**: the laptop has no ffmpeg and the Mini's footage bundle
(faster-whisper, imageio-ffmpeg) is not installed (11 October 2026); the samples were made
with `--locate-only`: CH 25.455 (Ständerat, 29 September), AT NR sitting 96 (23 September),
FR 9 October, BE plenary 143 (8 October), all speakers located.

## Debate report, new countries (11 October 2026)

`tools/country_debate_report.py` (src/country_debatereport.py) is `debate_report.py` for
the countries whose speeches we store: NL, CH, AT, FR and BE. After a debate it writes the
report (English) and draft social copy, DMs Chris alone for approval, and only after an
explicit approval makes the Slack canvas, shared with Chris alone. Manual; no job.

    python3 tools/country_debate_report.py --country be --date 2026-10-08 --list
    python3 tools/country_debate_report.py --country be --date 2026-10-08 --debate 56/143-13
        [--item KEY | --pack data/packs/<folder>] [--clips data/clips/<folder>] [--live] [--reads FILE]
    python3 tools/country_debate_report.py --report data/debate-reports/<folder> --render [--dm]
    python3 tools/country_debate_report.py --report data/debate-reports/<folder> --approve --by "Chris"
    python3 tools/country_debate_report.py --report data/debate-reports/<folder> --publish

**Inputs.** Speeches from the store (`<cc>_speeches`, the weekly's chamber step), or the
day read from the source into memory (`--live`, the country's own collector, as the live
read does; nothing stored), or a clip pack's recorded passages (`--from-clips`). One
passage per speaker, whole sentences of their own words (src/country_clips.choose_passage),
checked verbatim against the stored speech. Speakers matched to members by the source's
id, else by name (src/country_live.match_member). The debate's own bill is found by a
reference printed in its title (BE 1338, CH 25.455), by `--item`, or from a debate pack;
then every vote on it (decisive first, at most eight) and the latest decisive votes on
the same areas, each with its tally, group split, vote meaning (src/vote_meanings.py) and
each speaker's position. A clip pack for the same debate (`data/clips/`) is linked, with
the credit the post text needs, or the note that FR and BE need the parliament's agreement.

**Text.** No paid AI. Our sentences are fixed templates over the record. The only other
text is the English translation of each quotation, the debate's title and each vote's
question: a person writes it into the report's `translations.yaml` (`english:`, `by:`),
or the free session judge on the Mini fills it (below). Until then each reads
"[translation pending]" and publishing refuses. Social copy is a draft for a person:
lead posts (X, Facebook, Instagram), one post per member with the original beside the
translation, a thread; `[ACTION LINK]` where our page goes; nothing is posted.

**No verdicts before sign-off.** Until every reading in the sign-off scope of the votes
shown is CONFIRMED (and at least one), the report, the social copy and the canvas say
AWAITING SIGN-OFF, describe what was said and how members voted, and place nobody; a check
refuses verdict words in our own text. Once confirmed, each speaker's vote reads "with us"
or "against us" with the signer's name, and a "where the speakers stand" list appears;
a speaker who sounded unlike their confirmed vote is named only with a read of their
words (`--reads`, the live read's file). Votes derived from a group's show of hands (X5)
never place a member.

**Approval and the canvas.** `--approve --by NAME` records the approval against a sha256
of report.md and social.md: change either afterwards and it lapses. `--publish` refuses
without it (and on failed checks unless `--force`; a SAMPLE never), then creates the
canvas with the UK's code (src/publish.slack_preview_canvas): access for Chris's user id
alone, the link DMed to him, never a channel or a social network. A second `--publish`
rewrites the same canvas in place (src/publish.slack_update_canvas, as
tools/republish_canvas.py does). Chris shares it onward himself.

**Translations by the session judge** (on the Mini, the work account's plan, no API key):

    cd ~/runner/parl-monitor   # or the dev clone; the report folder must be there
    SESSION_JUDGE_PROMPT="$(python3 tools/country_debate_report.py --prompt)" \
      bash tools/session_judge.sh tools/country_debate_report.py 40 20 --report data/debate-reports/<folder>
    python3 tools/country_debate_report.py --report data/debate-reports/<folder> --render --dm

Each round writes the pending items to a queue in a fresh folder, `claude -p` fills the
TRANSLATION lines, and `--queue-in` reads them back strictly (a known pending id, once, one
line, not longer than the original allows; em dashes turned into commas). Translations are
kept by the words they translate, so a regenerated report keeps them.

**Folder** `data/debate-reports/<cc>-<date>-<slug>/` (never inside a debate pack, so the
Sunday Drive step never uploads an unapproved report): `inputs.json` (what was gathered:
rendering needs no store), `translations.yaml`, `report.md`, `social.md`, `report.json`
(checks, approval, DMs, canvas).

Samples (SAMPLE, translations pending, nothing confirmed), hand-checked:
`docs/debate-report-samples/` BE 8 October (the bereavement-leave-around-euthanasia bill,
1338: seven speakers, both votes found by the number in the title), CH 29 September
(25.455, the constitutional amendment on bodily self-determination: the Nationalrat's vote
not to proceed, 127 to 66, found by its Geschäftsnummer), AT 23 September (the urgent
motion on child protection: party-group votes, derived and labelled), FR 6 October
(violence against women and children: twelve of nineteen speakers), NL 7 October
(Demonstratierecht, read live: words only, the store held no Dutch votes).
