# Settled positions, version 2: Chris's message of 20 October 2026

Chris set these positions himself, in the session that built the automatic
vote verdicts (src/vote_verdicts.py), after seeing which areas of
config/settled_positions.yaml were only `partial` or listed as NOT COVERED.
His message, verbatim (spelling as sent):

> we're against embryology and IVF, in favour of privacy and against Digital ID, pandemic treaty measures on freedom grounds and chat control. Conversion practice bans will harm parental rigts and free speech. Prostitution beyond coerced adults should be banned. We are against same-sex marriage.

Christopher, 20 October 2026.

This file is the SOURCE that config/settled_positions.yaml cites for each of
the lines below (tests/test_vote_verdicts.py checks every quoted position
appears, word for word, in the file it cites). Nothing here goes beyond his
words.

## How each line maps onto the areas

| Area | His words | Settled |
|---|---|---|
| 10 Surrogacy and embryology | "against embryology and IVF" (embryo research and IVF), beside the existing "opposed to commercial surrogacy" | `full` (was `partial`) |
| 7 Free speech, privacy and civil liberties | "in favour of privacy and against Digital ID, pandemic treaty measures on freedom grounds and chat control" | `partial` still: blasphemy laws at home remain NOT COVERED, which he did not settle |
| 4 Conversion practices | "Conversion practice bans will harm parental rigts and free speech" (a vote against or narrowing a ban is with us) | `full` (was `partial`) |
| 12 Prostitution, trafficking and sexual exploitation | "Prostitution beyond coerced adults should be banned", beside the signed "to recognise coerced and controlled adults as victims of sexual exploitation" | `full` (was `partial`) |
| 9 Marriage and family | "We are against same-sex marriage" (a written position now, not only the UK precedents) | `full` (as before) |

## What it changes for the verdicts

The positions are versioned PER AREA from version 2: each area records the
version it last changed in (`changed_in`). A judge answer is offered again
only when an area among the vote's areas changed after the answer was made,
and then only an UNCLEAR (most were unclear because the area was NOT
COVERED); a YES or NO already given stands. Votes in areas whose positions did
not change are not offered again (src/vote_verdicts.py, POSITIONS VERSIONED
PER AREA).

Bill directions that follow directly from these words and were already
drafted in a stance file are recorded in config/bill_directions.yaml
(`bills:`), each quoting the stance file and the line above it applies.
