# PEI Hansards, 2010-14 and 2020-22: recorded divisions the reader does not read

From the raw archive of 11 December 2026 (the reader's own pdf_text). Nothing was stored.

| Years | Hansards | Days with a division | Divisions | parse_votes |
|---|---|---|---|---|
| 2010-14 | 18 | 6 | 10 | 0 |
| 2020-22 | 42 | 11 | 13 | 0 |
| Total | 60 | 17 | 23 | 0 |

Each of the 23 has "[The bells were rung]" and at least one Clerk's roll call; the two counts agree on every day.

Why none is read:

- Those of 2010 and 2020-22 (14) are called "standing vote", which _TRIGGER does not match ("Recorded
  division ... requested" only; 2022-03-01 says "Recorded division, please").
- The 2014 divisions match _TRIGGER on most days, but parse_votes then wants YEAS / NAYS heads with
  surnames, and these years print a sentence: "Clerk: The hon. Minister of Finance, ... the hon. Member
  from X". Members are named by office or riding, so each office needs its holder on the day.

pe-old-votes.tsv: date, divisions, parse_votes, first roll call's first 300 characters.
pe-old-votes-full.tsv: adds Clerk turns and the count of "hon." names a side (";" between divisions, "+" between
sides). Those counts are indicative: a title like "Minister of Agriculture and Land, Justice and
Public Safety" is one member, and 2022-03-01's list is broken off at "Ernie" and resumes.
txt/: the reader's text of the 17 days. count.py: the count.
