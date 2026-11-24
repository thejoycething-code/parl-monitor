'use strict';
// Who this deployment serves: CitizenGO staff (the default) or allies.
//
// 24 November 2026 (Chris: share the monitor with allied organisations, first a
// few people from FACL, with "financial and campaign data" removed; CitizenGO
// signed off). One codebase, two Vercel projects. MCP_AUDIENCE=allies switches
// every part that differs, and each switch fails towards less, never more:
//
//   keys     pm_ally_tokens, never pm_access_tokens: an ally's key cannot open
//            the staff connector, and a staff key cannot open this one
//   data     public.pm_sql_ally, which runs as pm_ally_reader and can read only
//            what tools/mcp_sync.py granted under src/ally_policy.py
//   sign-in  Google sign-in is off: allies come in with a key
//   tools    the allies' set (mcp/tools.js): no drafted asks, responses or
//            campaign outcomes, cleaned profile and edition copies
//
// Read per call, not at load, so the suites can test both audiences.

function audience() {
  return String(process.env.MCP_AUDIENCE || '').trim().toLowerCase() === 'allies' ? 'allies' : 'staff';
}

const isAllies = () => audience() === 'allies';
const tokenTable = () => (isAllies() ? 'pm_ally_tokens' : 'pm_access_tokens');
const sqlFunction = () => (isAllies() ? 'pm_sql_ally' : 'pm_sql');

module.exports = { audience, isAllies, tokenTable, sqlFunction };
