# The Parliamentary Monitor MCP

A read-only connector that lets CitizenGO staff ask Claude about the monitor's
data: members' records and stance scores, the 5CA sheets, profiles, editions,
and any table in the store. Internal use first (Chris, 22 October 2026: "for
internal use first so it should get everything readable"). Sharing with allies
is a second deployment of the same code, without CitizenGO's financial and
campaign data: see docs/allies-connector.md (24 November 2026).

Approved by Carlo and Ignacio through the AI Support form (Asana task
1219781545320144), at about $10 a month for a Micro Supabase project.

## How it fits together

```
Mac Mini, daily 06:00 London
  jobs/mcp-sync.sh -> tools/mcp_sync.py
      reads data/parl-monitor.db (read-only), data/5ca, profiles, editions
      writes schema pm in Supabase as role pm_sync
                    |
                    v
Supabase "parl-monitor" (London)
  schema pm        every store table, plus _fiveca, _profiles, _editions,
                   _tables, _sync_runs. Not exposed through the REST API.
  public.pm_sql    one read-only SELECT, run as pm_reader, 10 s limit,
                   2,000 row cap; executable by service_role only
  public.pm_access_tokens, public.pm_auth_failures   sign-in state
                    ^
                    |
Vercel "cgo-political-monitor-mcp" (mcp_server/ + the website, docs/one-vercel-project.md)
  /api/mcp         MCP over HTTP: the tools in mcp_server/mcp/tools.js
  /api/oauth/*     OAuth 2.1 with Google sign-in for citizengo.net accounts
```

The server is the organic posts MCP's (citizengo-meta-reports) HTTP and
sign-in code, ported as is: the same OAuth flow, brute-force guard, origin
check and per-person tokens, with the tables renamed `pm_*` and tokens
prefixed `pmon_`. Its tests came with it (`npm test` in `mcp_server/`).

## Tools

| Tool | What it answers |
| --- | --- |
| `list_coverage` | What is held, by country, and how fresh the copy is |
| `find_members` | UK members and every profiled member elsewhere, by name |
| `get_member` | One member's record on our issues, with stance and 5CA placements |
| `get_member_brief` | A one-page briefing on a UK MP or peer, for a meeting or a call (src/mp_brief.py) |
| `get_bill_targets` | A live bill's target list: the persuadable, ranked with reasons, and the allies. UK board bills by default; `country: "us"` for US Congress bills (src/bill_targets.py, built daily by tools/mcp_profiles.py) |
| `get_response_draft` | CitizenGO UK's drafted responses to open consultations and calls for evidence on our issues; no key lists what is open |
| `get_5ca_sheet` | A country's sheets, or one sheet's rows by placement |
| `list_editions`, `get_edition` | The published editions |
| `describe_tables`, `describe_table` | The store's tables, columns and notes |
| `query_sql` | Any single read-only SELECT over the copy |

Every answer that carries a score or placement says it is a draft, until the
Position and Movability rework lands.

## Signing in

People sign in with **Google**, and only with Google. Add the connector URL in
Claude, choose "Continue with Google" on the consent page, and use a
citizengo.net account. Only verified Workspace accounts on
`ALLOWED_GOOGLE_DOMAINS` get through. With Google sign-in on, the consent page
has no token field and refuses a token posted to it (Carlo, 10 November 2026).

- An access token lasts one hour; Claude then refreshes it. Sign-in asks Google
  for offline access, and Google's refresh token for the person rides,
  encrypted (AES-256-GCM, key derived from `OAUTH_SIGNING_SECRET`), inside the
  MCP refresh token. Nothing is stored on the server. Every refresh asks Google
  whether the account is still active, so **suspending or deleting someone's
  Google account ends their MCP session within the hour**, with no regular
  re-sign-in. If Google cannot be reached, the refresh fails with 503 and
  nothing is issued.
- A session without a Google refresh token (Google sent none, or it predates
  10 November 2026) ends seven days after its Google sign-in.
- Every request and every refresh also re-checks the email's domain and
  `MCP_REVOKED_EMAILS`. To cut one person off at once, before their Google
  account is suspended, add their address there in Vercel and redeploy: their
  next call is refused. Changing a password alone is not enough; suspension,
  deletion, or removing the app's access in the Google Admin console is.

**Machine credentials** (`pmon_` tokens) never sign in on the consent page.
They are sent as `Authorization: Bearer` on `/api/mcp` and logged by name with
`kind: "machine"`. `npm run tokens -- add <name> --note "..."` prints one once
(only its SHA-256 hash is stored); `revoke`, `rotate` and `list` as the usage
line says. The only one is `social-desk`, the organic connector's Parliament
feed.

The call log (Vercel runtime logs) records who, whether a person or a machine,
and which tool, for every `tools/call`; for `query_sql` it also keeps the SQL
text, up to 4,000 characters. The rate limit is 60 calls a minute per identity.

## Setting it up (once)

1. **Supabase.** Create the project (`parl-monitor`, London, Micro) in the
   CitizenGO Teammates organisation. Run `mcp_server/sql/setup.sql` in the SQL
   editor. Then set the sync role's password there, never in a file:
   `alter role pm_sync with password '<generated>';`
2. **The Mini.** In `~/runner/env`:
   `PM_SYNC_DSN=postgresql://pm_sync.<project-ref>:<password>@<pooler host>:5432/postgres`,
   the "Session pooler" string from the project's Connect panel with the user
   changed to `pm_sync.<project-ref>` (session mode, port 5432: the sync holds
   transactions open across COPY), then
   `~/runner/venv/bin/pip install 'psycopg[binary]==3.3.6'`.
   First copy, by hand (about 3 GB):
   `JOB_TIMEOUT=14400 tools/mini_run.sh mcp-sync`.
   Then install `ops/launchd/net.citizengo.parlmonitor.mcp-sync.plist` as its
   comment says.
3. **Google.** In the Google Cloud console, an OAuth client (Web application)
   with the redirect URI `<origin>/api/oauth/google/callback`. The organic
   MCP's client can be reused by adding this redirect to it.
4. **Vercel.** A project in the citizen-go-teammates team with root directory
   `mcp_server`, no build step. Environment variables (Production):

   | Variable | Value |
   | --- | --- |
   | `SUPABASE_URL` | `https://<project-ref>.supabase.co` |
   | `SUPABASE_SERVICE_KEY` | the project's service role key |
   | `OAUTH_SIGNING_SECRET` | 48 random bytes, base64url |
   | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | from step 3 |
   | `ALLOWED_GOOGLE_DOMAINS` | `citizengo.net` |
   | `PUBLIC_ORIGIN` | the deployment's https origin |

   `MCP_TOKENS` is optional (break-glass `name:token` pairs). The test-only
   switches (`GUARD_DURABLE=off`, `TOKEN_STORE=off`, the `GOOGLE_*_URL`
   overrides, `MCP_PUBLIC`) are refused or ignored on production.
5. **Claude.** Add a custom connector with `<origin>/api/mcp` and sign in.

## Running the checks

```bash
cd mcp_server && npm test                                     # tools, OAuth, security
python3 -m unittest tests.test_mcp_sync                       # the sync, no database
PM_SYNC_TEST_DSN="host=... dbname=<disposable> user=pm_sync" \
  python3 -m unittest tests.test_mcp_sync                     # plus a whole sync
python3 tools/mcp_sync.py --dry-run                           # fingerprints only
```

The whole-sync test empties schema pm in the database it is given: point it at
a scratch database with `setup.sql` applied, never at the live project.

## Notes

- Two store tables are never copied (`HIDDEN` in tools/mcp_sync.py, Chris,
  10 November 2026): `api_spend`, the pipeline's ledger of paid AI calls, and
  `looker_campaigns`, CitizenGO's campaign results from Looker. Both stay in
  the store for the jobs that use them.
- Sign-in is Google only for people (Chris, 10 November 2026). The one
  machine credential is `social-desk`, the organic MCP's Parliament feed.
- pm_reader, checked live on 10 November 2026: no pg_net, http or dblink
  extension is installed; it cannot run pg_read_file, pg_read_binary_file,
  pg_ls_dir or lo_import; it cannot read pm_access_tokens; and
  `set_config('statement_timeout', '0', true)` inside the query does not lift
  the 10-second limit (the query was cancelled at 10 s), nor can it turn off
  read-only or change role.
- Measured on the 22 October store: 479 tables and 18.7 million rows became
  3.25 GB in Postgres (the 8 GB a Micro project includes covers years of the
  0.63 GB a year the store grows). A full copy took 2.5 minutes on a fast
  link; a night with nothing changed, about 40 seconds of fingerprinting.
- A table whose SQLite primary key holds duplicates or NULLs is copied
  without the key, and the log says so.
- Big tables (22 November 2026): by then the copy was 10.4 GB (27 million
  more rows of votes since October) and the Supabase disk had grown on its own
  from 8 to 18 GB. 3.4 GB of that was indexes, 2.9 GB of it the primary keys
  of the big vote tables, with no recorded use. A table of 1 million rows or
  more (BIG_ROWS) is now copied in its key order with a small BRIN index on
  the key's first column (the division) in place of the key; the member
  indexes stay. Copies still in the old form are redone three a night
  (MIGRATE_PER_RUN), so the rewrite never floods the write-ahead log. The disk
  never shrinks by itself: Supabase right-sizes it (1.2x the database) only at
  a project upgrade.
- Vote arrays (15 December 2026): the copy had grown to 12 GB, 7.1 GB of it
  vote rows, where Postgres's per-row overhead dominates however the columns
  are typed. A big table with a compound key is now stored as one row per
  division in `pm.<table>__arr` (integer arrays into `pm.<table>__keys`), and
  `pm.<table>` is a view that unnests it in the old columns, order and types.
  Chile's votes went from 191 MB to 37 MB; one division reads in 4 ms, one
  member's every vote in about 1 s. Old copies move three a night. ARRAY_SKIP
  in tools/mcp_sync.py keeps a table in the row form if a lookup gets too slow.
  `pm._ally_fiveca` is a view over `_fiveca` instead of a 326 MB copy.
- **Lookup (15 December 2026).** `select * from lookup(null::hu_votes, 'member_id', '<id>')` returns the rows a `WHERE member_id = ...` would, straight from the arrays (Hungary: 0.2 s against 6 s through the view). Any pm table, any column; the caller's own rights; the sync remakes it each run (tools/mcp_sync.py, LOOKUP_SQL).
- `pm_auth_failures` keeps 30 days; the sync prunes it.
- Every tool answer is framed as quoted data: a notice, then the text between
  `<<monitor-data TAG>>` markers with a random tag per answer, so quoted text
  cannot fake the end marker (Carlo, 10 November 2026). The server's
  instructions to Claude say the same. Not a guarantee against a malicious
  speech or bill, so the connector stays read-only and is not paired with
  connectors that write in automations.
- Votes and speech records are never pruned (Chris, 22 October 2026).
