-- The Parliamentary Monitor MCP's Supabase project ("parl-monitor", London).
-- Applied once, by hand, in the SQL editor or through the Supabase connector.
-- Idempotent: safe to run again after an edit.
--
-- Three roles, three jobs:
--
--   pm_sync     LOGIN. The Mac Mini's nightly copy (tools/mcp_sync.py) logs in
--               as this role through the session pooler. It owns schema pm and
--               everything in it, and nothing else: it cannot read or write the
--               token and failure tables in public.
--   pm_reader   NOLOGIN. Owns the one function the MCP calls for data,
--               public.pm_sql, which runs as this role (SECURITY DEFINER). It can
--               SELECT in schema pm and nothing more, so a query that reaches it
--               cannot write, whatever its text says.
--   service_role  Supabase's own. The MCP on Vercel holds its key, as the
--               organic posts MCP does, for the token and failure tables and to
--               call pm_sql. pm_sql is executable by service_role ONLY.
--
-- Schema pm is NOT exposed through the REST API (Supabase exposes public and
-- graphql_public), so the copied store is reachable only through pm_sql.
--
-- After applying, set pm_sync's password (never in this file):
--     alter role pm_sync with password '<generated>';
-- and put the pooler URL in ~/runner/env on the Mini as PM_SYNC_DSN
-- (docs/mcp-server.md).

do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'pm_sync') then
    create role pm_sync login noinherit;
  end if;
  if not exists (select 1 from pg_roles where rolname = 'pm_reader') then
    create role pm_reader nologin noinherit;
  end if;
end
$$;

-- postgres must be able to SET ROLE to hand objects to these roles (PG16+ no
-- longer grants that to a role's creator automatically).
grant pm_sync to postgres;
grant pm_reader to postgres;

create schema if not exists pm authorization pm_sync;
grant usage on schema pm to pm_reader;
grant select on all tables in schema pm to pm_reader;
alter default privileges for role pm_sync in schema pm grant select on tables to pm_reader;

-- The sync's bookkeeping, owned by pm_sync like everything else in pm.
set role pm_sync;

-- One row per copied store table: what it held when copied and how to read it.
create table if not exists pm._tables (
  name        text primary key,
  rows        bigint      not null,
  fingerprint text        not null,
  columns     jsonb       not null,       -- [{"name":..,"type":..}] as copied
  create_sql  text,                       -- the store's own CREATE TABLE, comments included
  synced_at   timestamptz not null default now()
);

-- One row per nightly run.
create table if not exists pm._sync_runs (
  id            bigint generated always as identity primary key,
  started_at    timestamptz not null,
  finished_at   timestamptz,
  store_sha256  text,                     -- data/parl-monitor.db.json's sha256
  store_published_utc text,               -- and when that store was published
  tables_loaded int,
  tables_kept   int,
  note          text
);

-- The latest copy of every 5CA sheet (data/5ca/*.csv), one row per decision-maker.
create table if not exists pm._fiveca (
  sheet          text not null,           -- file name without .csv
  country        text not null,           -- 'uk', 'ca', 'au', ... ; 'prov' = Canadian provinces
  chamber        text,                    -- 'commons', 'peers', 'senate', ... ; null where the sheet does not say
  issue          text not null,
  sheet_date     date,                    -- from the file name where it carries one
  row_no         int  not null,
  decision_maker text not null,
  placement      text,                    -- '++', '+', '0', '-', '--' or null
  target         text,
  based_on       text,
  confidence     text,
  evidence_items int,
  data           jsonb not null,          -- every column of the row as written
  primary key (sheet, row_no)
);

-- Member profiles (profiles/<cc>/*.md, tools/member_profiles.py).
create table if not exists pm._profiles (
  country text not null,
  file    text not null,                  -- e.g. 'de/aaron-valent-68944.md'
  name    text not null,
  body    text not null,
  primary key (file)
);

-- Published editions and briefs (editions/*.md).
create table if not exists pm._editions (
  file      text primary key,
  country   text,
  published date,
  body      text not null
);

-- The campaigns calendar (src/moments.py), worked out at each sync (E4,
-- 22 November 2026: the desk's Calendar reads it). tools/mcp_sync.py also
-- creates it if absent.
create table if not exists pm._moments (
  key   text primary key,
  date  date,
  kind  text,
  title text,
  url   text,
  note  text
);

reset role;

-- Read-only SQL for the MCP. The query runs as pm_reader inside a read-only
-- transaction with a ten-second limit, wrapped as a subquery so a second
-- statement cannot ride along (the newline after it keeps a trailing -- comment
-- from swallowing the wrapper), and returns at most max_rows rows as JSON.
create or replace function public.pm_sql(q text, max_rows int default 500)
returns jsonb
language plpgsql
security definer
set search_path = pm, pg_catalog
set statement_timeout = '10s'
as $$
declare
  body text := regexp_replace(q, '[;[:space:]]+$', '');
  out  jsonb;
begin
  set local transaction_read_only = on;
  if body ~ ';' then
    raise exception 'one statement only';
  end if;
  execute format(
    'select coalesce(jsonb_agg(r), ''[]''::jsonb) from (select * from (%s
) q limit %s) r',
    body, greatest(1, least(coalesce(max_rows, 500), 2000)))
  into out;
  return out;
end
$$;

-- A new owner needs CREATE on the schema, which Supabase no longer grants on
-- public (refused on the live project, 22 Oct 2026): lend it for the change.
grant create on schema public to pm_reader;
alter function public.pm_sql(text, int) owner to pm_reader;
revoke create on schema public from pm_reader;
revoke all on function public.pm_sql(text, int) from public, anon, authenticated;
grant execute on function public.pm_sql(text, int) to service_role;

-- Per-person tokens and the brute-force counter: the organic posts MCP's own
-- tables, renamed (citizengo-meta-reports, sql/schema.sql, 30 Aug and 3 Sep 2026).
create table if not exists public.pm_auth_failures (
  id          bigint generated always as identity primary key,
  source_hash text        not null,
  endpoint    text        not null,
  at          timestamptz not null default now()
);
create index if not exists pm_auth_failures_lookup on public.pm_auth_failures (source_hash, at desc);
alter table public.pm_auth_failures enable row level security;
revoke all on public.pm_auth_failures from anon, authenticated;
-- Retention: the nightly sync deletes failures older than 30 days. A DELETE by
-- the sync, not a function, for the reason the organic MCP gives (a public
-- function is a REST endpoint). RLS is on, so pm_sync needs a policy too.
grant select, delete on public.pm_auth_failures to pm_sync;
drop policy if exists pm_sync_prune on public.pm_auth_failures;
create policy pm_sync_prune on public.pm_auth_failures for all to pm_sync using (true);

create table if not exists public.pm_access_tokens (
  id           bigint generated always as identity primary key,
  name         text        not null,
  token_hash   text        not null,
  note         text,
  created_at   timestamptz not null default now(),
  created_by   text,
  last_used_at timestamptz,
  revoked_at   timestamptz,
  expires_at   timestamptz,
  constraint pm_access_tokens_name_format check (name ~ '^[a-z0-9][a-z0-9-]{0,62}$'),
  constraint pm_access_tokens_hash_format check (token_hash ~ '^[0-9a-f]{64}$')
);
create unique index if not exists pm_access_tokens_one_active_per_name
  on public.pm_access_tokens (name) where revoked_at is null;
create unique index if not exists pm_access_tokens_hash on public.pm_access_tokens (token_hash);
create index if not exists pm_access_tokens_active on public.pm_access_tokens (revoked_at, expires_at);
alter table public.pm_access_tokens enable row level security;
revoke all on public.pm_access_tokens from anon, authenticated;
