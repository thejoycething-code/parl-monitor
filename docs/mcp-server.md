# The Parliamentary Monitor MCP

A read-only connector that lets CitizenGO staff ask Claude about the monitor's
data: members' records and stance scores, the 5CA sheets, profiles, editions,
and any table in the store. Internal use first (Chris, 22 October 2026: "for
internal use first so it should get everything readable"); sharing with allies
comes later and will need its own review of what is exposed.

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
Vercel "parl-monitor-mcp" (mcp_server/)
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
| `get_5ca_sheet` | A country's sheets, or one sheet's rows by placement |
| `list_editions`, `get_edition` | The published editions |
| `describe_tables`, `describe_table` | The store's tables, columns and notes |
| `query_sql` | Any single read-only SELECT over the copy |

Every answer that carries a score or placement says it is a draft, until the
Position and Movability rework lands.

## Signing in

Two ways, as on the organic MCP:

1. **Google** (the usual one). Add the connector URL in Claude, choose
   "Sign in with Google" on the consent page, and use a citizengo.net
   account. Only verified Workspace accounts on `ALLOWED_GOOGLE_DOMAINS` get
   through. To shut someone out before their account is closed, add their
   address to `MCP_REVOKED_EMAILS`.
2. **A personal token**, for a client that cannot do OAuth:
   `npm run tokens -- add <name> --note "Full Name"` prints a `pmon_` token
   once, valid 90 days. `revoke`, `rotate` and `list` as the usage line says.
   Only its SHA-256 hash is stored.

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
  personal-token exception is `social-desk`, the organic MCP's Parliament
  feed, which is a machine and cannot sign in with Google.
- Measured on the 22 October store: 479 tables and 18.7 million rows became
  3.25 GB in Postgres (the 8 GB a Micro project includes covers years of the
  0.63 GB a year the store grows). A full copy took 2.5 minutes on a fast
  link; a night with nothing changed, about 40 seconds of fingerprinting.
- A table whose SQLite primary key holds duplicates or NULLs is copied
  without the key, and the log says so.
- `pm_auth_failures` keeps 30 days; the sync prunes it.
- Votes and speech records are never pruned (Chris, 22 October 2026).
