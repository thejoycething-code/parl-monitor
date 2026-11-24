-- The allies' Parliamentary Monitor connector (24 November 2026).
-- Applied once, by hand, after setup.sql, in the SQL editor or through the
-- Supabase connector. Idempotent: safe to run again after an edit.
--
-- Chris, 24 November 2026: share the monitor with allied organisations (first
-- a few people from FACL), with CitizenGO's sign-off, but with "financial and
-- campaign data" removed. The allies' deployment (MCP_AUDIENCE=allies) reads
-- the same nightly copy as the staff one, through its own role and function:
--
--   pm_ally_reader  NOLOGIN. Owns public.pm_sql_ally and runs every allies'
--                   query. It has USAGE on schema pm and SELECT on nothing by
--                   default: the nightly sync (tools/mcp_sync.py ally_refresh)
--                   grants it exactly the tables src/ally_policy.py allows and
--                   revokes the rest. A table the sync has just swapped in has
--                   no grant until then: new data stays hidden until it passes.
--   pm_ally_tokens  the allies' keys, in a table of their own. The staff
--                   connector reads pm_access_tokens only, so an ally's key can
--                   never open the staff connector, whatever it is.
--
-- Nothing here touches pm_reader, pm_sql or pm_access_tokens.

do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'pm_ally_reader') then
    create role pm_ally_reader nologin noinherit;
  end if;
end
$$;

grant pm_ally_reader to postgres;
grant usage on schema pm to pm_ally_reader;
-- No default privileges: pm_sync owns the copies and, as their owner, grants
-- this role the allowed ones each night. It needs no membership to do so.

-- Read-only SQL for the allies' connector: pm_sql with the allies' role.
create or replace function public.pm_sql_ally(q text, max_rows int default 500)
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

grant create on schema public to pm_ally_reader;
alter function public.pm_sql_ally(text, int) owner to pm_ally_reader;
revoke create on schema public from pm_ally_reader;
revoke all on function public.pm_sql_ally(text, int) from public, anon, authenticated;
grant execute on function public.pm_sql_ally(text, int) to service_role;

-- The allies' keys. name is "<org>--<person>" (e.g. "facl-example--jane"), so
-- one organisation can be cut off at once (npm run tokens -- --allies revoke-org).
create table if not exists public.pm_ally_tokens (
  id           bigint generated always as identity primary key,
  name         text        not null,
  org          text        not null,
  token_hash   text        not null,
  note         text,
  created_at   timestamptz not null default now(),
  created_by   text,
  last_used_at timestamptz,
  revoked_at   timestamptz,
  expires_at   timestamptz,
  constraint pm_ally_tokens_name_format check (name ~ '^[a-z0-9][a-z0-9-]{0,40}--[a-z0-9][a-z0-9-]{0,40}$'),
  constraint pm_ally_tokens_org_matches check (name like org || '--%'),
  constraint pm_ally_tokens_hash_format check (token_hash ~ '^[0-9a-f]{64}$')
);
create unique index if not exists pm_ally_tokens_one_active_per_name
  on public.pm_ally_tokens (name) where revoked_at is null;
create unique index if not exists pm_ally_tokens_hash on public.pm_ally_tokens (token_hash);
create index if not exists pm_ally_tokens_org on public.pm_ally_tokens (org, revoked_at);
alter table public.pm_ally_tokens enable row level security;
revoke all on public.pm_ally_tokens from anon, authenticated;

-- Check after the first sync that ran ally_refresh: allies can read the
-- allowed tables and none of the denied ones. Both counts should be 0.
--   with t as materialized (select c.oid, c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
--     where n.nspname = 'pm' and c.relkind = 'r')
--   select count(*) from t where relname in ('campaign_performance', 'fundraising_series', '_profiles', '_editions', '_tables', '_fiveca')
--     and has_table_privilege('pm_ally_reader', t.oid, 'SELECT');
--   (Materialized first: Postgres may otherwise test tables outside pm and fail.)
--   select count(*) from information_schema.column_privileges
--     where grantee = 'pm_ally_reader' and table_schema = 'pm'
--     and column_name ~* '(^|_)(amount|donations?|raised|revenue|spend|budget|supporters?)(_|$)'
--     and table_name not in ('mp_ads', 'member_interest', 'us_disclosures', 'ec_donations', 'eu_ecis');
