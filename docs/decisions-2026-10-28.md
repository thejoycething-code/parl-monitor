# Chris's answers on the decisions page, 28 October 2026

Chris answered every open question in the country decision logs on the
decisions page (https://claude.ai/artifact/5XhgRBXAFn8Fqxbw8QZbCZ), finishing
just after midnight on 28 October 2026. Each answer is recorded on its entry
in `config/decisions-<cc>.yaml` (`status: decided`, `decided_on: 2026-10-28`,
`draft: false`, his choice and any note quoted in `outcome`). This file holds
the two answers that cover every country and so have no single log, and the
list of what each answer set in motion.

## The two questions for every country

**Children online.** Asked: is protecting children online with us or against
us? (The UK had signed "protect children from social media and smartphones in
schools" as with us; on 12 October Chris ruled "Children online: same as
France, against".) Chris did not pick an option. His note, verbatim:

> We're against age-gating the internet as it brings in Digital ID through the backdoor and there are other less draconian means of keeping children off the internet.

Applied as a position on area 7 in `config/settled_positions.yaml`
(version 4). The bill-directions theme "children online" (against) already
matches it.

**The UK's own divisions.** Asked separately the same night, Chris wrote:

> On UK under 16s, we are not in favour of a social media ban. On phones in schools, we are interested but we won't score the vote.

Applied in `config/vote_tracker.yaml` (issue `children-social-media`):
divisions 2270, 2271, 2320 and 2338 (the Lords' under-16 social media ban and
the VPN age checks) now count Aye, against the ban, as ours; divisions 1950,
2275 and 2323 (phones in schools) are `our_side: unscored`, so both lobbies
are held at 0 in the 5CA (src/trackerledger.py) and the vote pages show them
as evidence only. The issue's stance phrase is now "against an under-16 social
media ban and the age checks it needs", a precedent on area 7 in
`config/settled_positions.yaml`; the old phrase leaves area 6.

**Core votes.** Asked: keep your two UK rules for every country? Chris chose
"Keep for every country". So anyone who voted for abortion decriminalisation
is fixed at -- on abortion, and anyone who voted for assisted suicide can't be
++, in every parliament (`config/core_votes.yaml`, PR #491).

## What was applied in the repository

- Readings signed as Chris chose: US Congress (47), Ireland (15; the Civil
  Liability bill's reading is held back, as its flag asks a question only he
  can answer), Australia (9), Switzerland (26 evidence-only readings after a
  skim), Netherlands (5), Argentina (2), Portugal (2 procedural), Austria (the
  Bundesrat's 56-0 vote, not placeable), Croatia (the femicide inquiry, not
  placeable), Belgium (the euthanasia bereavement-leave vote at - rather than
  --, as his note says), and the EU's Islamist entryism resolution
  (the whole-text vote only, signed with us on his 12 October ruling on the
  French bill; its 101 other roll calls are not placeable).
- Bill sides confirmed: Belgium 56/1338 (against), Hungary T/294 (with),
  Spain 15/122/000006 (with).
- Readings Chris asked Claude to write, written and confirmed:
  - Brazil, PEC 164/2012: the CCJC vote, Yes is with us (++).
  - Netherlands, Embryowet: four motions read by his 20 October line, and
    bill 36416 confirmed against.
  - France: the 97 votes whose side was unclear. Amendments tabled by the
    bill's opponents count Pour as + (a detail vote, so one step), articles of
    a bill against us count -, and votes that say nothing about our side are
    not placeable.
  - Switzerland, 24.026: each article vote scored "as the bill" by whether
    its lobbies matched the final vote (-- where they did, ++ where they
    reversed), the rest not placeable.
  - Croatia: the two inverted votes checked (the question put was "that the
    bill is not accepted") and confirmed.
- Italy's 149 votes needing reading wait on the amendment texts, which only
  the Mac Mini can fetch (jobs/amendtext-backfill.sh).

## Still to do

The answers that ask for work rather than a setting (Mac Mini runs, emails,
new readers, readings Chris asked Claude to write) are tracked in the thread
that applied these answers and listed in its report.
