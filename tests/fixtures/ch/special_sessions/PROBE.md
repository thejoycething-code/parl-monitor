# Special sessions with no stored votes: probe (14 November 2026)

Five special sessions have zero votes in the store but are marked complete:
5003 (Sondersession April 2016), 5008 (Sondersession Mai 2017), 5017
(Sondersession Mai 2019), 5119 (Ausserordentliche Session 2023, Credit Suisse)
and 5120 (Sondersession Mai 2023). Asked through src/http.py's HttpClient,
2 s between requests.

## The API has their votes

`Vote?$filter=Language eq 'DE' and IdSession eq <id>` (the query pull_nr_session sends):

| IdSession | Session | Vote rows |
|---|---|---|
| 5003 | Sondersession April 2016 | 80 |
| 5008 | Sondersession Mai 2017 | 94 |
| 5017 | Sondersession Mai 2019 | 109 |
| 5119 | Ausserordentliche Session 2023 | 25 |
| 5120 | Sondersession Mai 2023 | 169 |

The same votes by date (`VoteEnd ge datetime'..' and VoteEnd lt datetime'..'`)
carry the same IdSession and no other. 25-28 April 2016: 80 rows, all 5003.
11-13 April 2023: 25 rows, all 5119. 2-4 May 2023: 169 rows, all 5120.
Fields asked: ID, IdSession, SessionName, IdLegislativePeriod,
BusinessShortNumber, Subject, VoteEnd.

Staenderat transcript rows with a VoteId on those dates
(`MeetingCouncilAbbreviation eq 'S' and VoteId ne null`): April 2016 none,
May 2023 none, April 2023 12 (6 on 11 April and 6 on 12 April, IdSession '5119',
all `[NAM]`, so the PDF protocols exist). The Staenderat did not sit in the
April 2016 and May 2023 special sessions.

Session rows (sessions.json.gz): 5003 25-27 April 2016 Type 3 "Sondersession
(1 Woche)"; 5008 2-4 May 2017 Type 3; 5017 7-9 May 2019 Type 3; 5119 11-13 April
2023 Type 16 "Ausserordentliche Session", Abbreviation 'FS 23'; 5120 2-5 May
2023 Type 3. None overlaps another session; the neighbours are the ordinary
summer sessions (5004, 5009, 5018, 5121).

## Why the store has none: the collector, not the API

tools/ch_rollcalls.py `session_counts()` runs over **every** session of the
period after `pull_divisions()`, and sets `complete_at` on any session that
ended more than 21 days ago, is not in `nr_gaps`, and either found its SR
votes or needs none (`sr_needed` is false when `sr_spellings(name)` is empty,
which is every special session). A session that `pull_divisions()` never
reached is not in `nr_gaps` either: the time budget ran out ("time budget
reached after 0 sessions"), or the run yielded the lock. So it is marked
complete with 0 votes, and later runs skip it for good.

Regular sessions escaped only because they need SR votes (`sr_found` stays
empty for an unvisited session). The 13 November backfill runs fit this:
period 50 with a 242 s budget "reached after 0 sessions" (5003, 5008, 5017),
and the yielded period-51 run at 17:25 (5119, 5120).

Fix (not made here): mark complete only sessions `pull_divisions()` actually
read. For example, return the set of visited session ids and have
`session_counts` set `complete_at` only for those. Then clear `complete_at`
for the sessions marked complete with zero NR votes, so the next run reads them.
5119 also needs its 12 Staenderat PDF votes; its name has no SR spelling, so
the Bulletin path is skipped too.

## Files

* `vote_by_session_<id>.json.gz` for 5003, 5008, 5017, 5119, 5120
* `vote_by_date_2016-04`, `_2023-04`, `_2023-05` (.json.gz)
* `transcript_sr_2016-04`, `_2023-04`, `_2023-05` (.json.gz)
* `sessions.json.gz`: Session rows starting in Mar-Jun 2016, Apr-Jun 2017, Apr-Jun 2019 and Mar-Jun 2023
