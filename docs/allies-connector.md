# The allies' connector

24 November 2026. CitizenGO has signed off on sharing the Parliamentary Monitor with allied organisations. The first users are a few people from FACL. The rule is that allies get the parliamentary record but **none of CitizenGO's financial or campaign data**.

There is **one Supabase project and one Vercel deployment** (`parl-monitor-mcp`). Allies connect to a second endpoint on it, **`<connector origin>/api/allies`**, while staff keep `/api/mcp`. Each request is tagged with its audience (`lib/audience.js`), and every place the two differ fails towards showing less. Chris and staff keep full access to everything, real and personal data included: the hiding applies only to the allies' endpoint.

| | Staff (`/api/mcp`) | Allies (`/api/allies`) |
|---|---|---|
| OAuth | issuer `<origin>`, `/api/oauth/authorize`, `/api/oauth/token` | issuer `<origin>/allies`, `/api/oauth/allies/authorize`, `/api/oauth/allies/token`. Tokens carry the issuer and resource, so a token from one endpoint is refused by the other |
| Keys | `pm_access_tokens`, Google sign-in (citizengo.net), `MCP_TOKENS` | `pm_ally_tokens` only; no Google sign-in; no `MCP_TOKENS` break-glass |
| Data | `public.pm_sql` as `pm_reader` (all of `pm`) | `public.pm_sql_ally` as `pm_ally_reader` (only the tables granted each night) |
| Tools | all | no `get_response_draft`; `get_bill_targets` refuses `asks` and `outcomes`; profiles, editions and 5CA sheets come from cleaned `_ally_*` copies |
| Both | `get_roadmap`: features by country, with the UK as the yardstick | the same, plus the commitment text in the instructions and `list_coverage` |

## What allies cannot see, and where that is enforced

The rules live in **`src/ally_policy.py`**. `tools/mcp_sync.py` (`ally_refresh`) applies them at the end of every nightly sync.

- **Tables.** SELECT is granted only on tables that `allowed()` passes, and revoked from all others. A table is denied by name (money tables, `cgo_*` campaign tables, briefs, asks, drafts, verdicts, logs), by prefix or suffix, or because it has a money or audience column (`raised`, `donations`, `supporters`, `spend`, …). Public money about politicians stays visible: `mp_ads`, `member_interest`, `us_disclosures`, `ec_donations`, and the ECI signature counts in `eu_ecis`.
- **New tables fail closed.** The sync swaps each changed table in fresh, and a fresh table has no grant. Allies cannot see it until the policy has passed it.
- **Columns.** `items.owner` and `items.action_status` (staff names and their actions) are hidden. That table is granted column by column, so for `items` allies must name columns: `select *` is refused.
- **Text.** `clean_text()` removes the following from member briefs, bill target lists and editions: CitizenGO supporter counts, the "Our supporters" and "Ask" columns, `[ACT]` items, and `Owner:` lines. The `uk-asks` and `uk-responses` profile sets and `uk-targets/outcomes.md` are left out entirely. The 5CA sheets lose their `Evaluate` and `Actual vote` keys.

When checked on 24 November against all 631 live tables, the policy allowed 575 and denied 56. `tests/test_ally_policy.py` pins the rules.

## The naming trap, fixed for everyone

The five UK campaign tables used to be called `ca_campaigns`, `ca_predictions`, `ca_outcomes`, `ca_snapshots` and `ca_member_state`. Every other `ca_*` table is Canada. They are now **`cgo_*`**:

- In code: `src/evaluate.py`, `src/stance.py`, and `tools/cgo_campaign.py` (renamed from `ca_campaign.py`).
- In the store: `src/db.py` `_migrate_campaign_names` renames them, or merges them if both names exist. It is safe with delta merges.
- In the copy: `tools/mcp_sync.py` `LEGACY_NAMES` maps them.

From the first sync after this lands, both connectors show `cgo_*`, and `ca` always means Canada. The old `pm.ca_*` campaign tables in Postgres are dropped as "gone" by that sync.

## Setting it up (once)

1. **Database.** Run `mcp_server/sql/allies.sql` in the Supabase SQL editor. It is idempotent. It creates `pm_ally_reader`, `pm_sql_ally` and `pm_ally_tokens`, and does not touch any staff object.
2. **First grants.** Let the next nightly sync run, or run `tools/mcp_sync.py` by hand on the Mini. It prints `allies: N table(s) allowed, …`. Then run the two checks at the bottom of `allies.sql`. Both must return 0.
3. **Vercel.** Nothing to do: no new project and no new environment variables. The allies' endpoint ships with the staff connector. (`MCP_AUDIENCE=allies` still exists and forces allies mode on a whole deployment, should a separate one ever be wanted.)
4. **Keys.** Allies add a custom connector in Claude with the URL `<connector origin>/api/allies` and sign in with their key on the consent page (there is no Google option for them).

   Key names are `<org>--<person>`, so that a whole organisation can be cut off at once:

   ```bash
   npm run tokens -- --allies add facl-example--jane
   npm run tokens -- --allies list
   npm run tokens -- --allies revoke facl-example--jane
   npm run tokens -- --allies revoke-org facl-example
   ```

   The key is shown once. Send it by a private channel, never by email in the clear. Ally keys never expire (staff keys last 90 days): they stay until you revoke them, one person at a time or a whole organisation with `revoke-org`.
5. **Smoke test.** With an ally key, run `list_coverage`. It should show the commitment, and `cgo_*` should not appear. `query_sql` with `select * from campaign_performance` should return "permission denied". `get_bill_targets` with `asks: true` should be refused.

## Changing what allies see

Edit `src/ally_policy.py`, add a test in `tests/test_ally_policy.py`, and run the full suite. The change takes effect at the next sync. To check a decision against the live list, query `_tables` with its columns through the staff connector and run `allowed()` over it.
