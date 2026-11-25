'use strict';
// The one way the MCP reads the monitor: public.pm_sql over PostgREST.
//
// pm_sql (sql/setup.sql) runs a single read-only SELECT as pm_reader, with a
// ten-second limit and a row cap, over schema pm: the nightly copy of the store
// (tools/mcp_sync.py). The function is executable by service_role only, so the
// key used here is the project's service key, as in the organic posts MCP.
//
// Every value the tools put into SQL goes through lit() or ident(). The role
// can only read, so a slip here could expose nothing query_sql does not already
// offer, but the tools should still say exactly what they mean.

function base(url) {
  return String(url || '').trim().replace(/\/rest\/v1\/?$/, '').replace(/\/+$/, '');
}

const { sqlFunction } = require('./audience');

function pmStore({ url, serviceKey, fetchImpl = fetch }) {
  const b = base(url);
  // Fixed now, inside the request's audience, so the store cannot drift to
  // the staff function later in the request (lib/audience.js).
  const fn = sqlFunction();
  const headers = {
    apikey: serviceKey, Authorization: `Bearer ${serviceKey}`, 'Content-Type': 'application/json',
  };
  return {
    async sql(q, maxRows = 500) {
      // pm_sql for staff; pm_sql_ally (pm_ally_reader) for allies (lib/audience.js).
      const res = await fetchImpl(`${b}/rest/v1/rpc/${fn}`, {
        method: 'POST', headers, body: JSON.stringify({ q, max_rows: maxRows }),
      });
      const text = await res.text();
      let body;
      try { body = text ? JSON.parse(text) : null; } catch (e) { body = null; }
      if (!res.ok) {
        // PostgREST carries Postgres's own message; pass it on so a model can
        // correct its query rather than guess.
        const e = new Error((body && (body.message || body.hint)) || `HTTP ${res.status}`);
        e.code = 'SQL';
        throw e;
      }
      return Array.isArray(body) ? body : [];
    },
  };
}

// A SQL string literal.
function lit(v) {
  if (v === null || v === undefined) return 'NULL';
  return `'${String(v).replace(/\u0000/g, '').replace(/'/g, "''")}'`;
}

// A whole number within bounds, or the default.
function int(v, dflt, min, max) {
  const n = Number.parseInt(v, 10);
  if (!Number.isFinite(n)) return dflt;
  return Math.max(min, Math.min(max, n));
}

// A LIKE pattern for "contains", with the user's own % and _ taken literally.
function likeContains(v) {
  return lit(`%${String(v || '').replace(/[\\%_]/g, (c) => `\\${c}`)}%`);
}

// A quoted identifier, for a table name a person asked about.
function ident(name) {
  return `"${String(name).replace(/"/g, '""')}"`;
}

module.exports = { pmStore, lit, int, likeContains, ident };
