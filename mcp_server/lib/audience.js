'use strict';
// Who a request is served for: CitizenGO staff (the default) or allies.
//
// 24 November 2026 (Chris: share the monitor with allied organisations, first a
// few people from FACL, with "financial and campaign data" removed; CitizenGO
// signed off). Chris, the same day: one project to manage, not two. So ONE
// deployment serves both, by path:
//
//   /api/mcp      staff   (unchanged)
//   /api/allies   allies  (api/allies.js), with its own OAuth issuer `/allies`
//                         (api/oauth/allies/*), so a token minted for one path
//                         is refused on the other (lib/oauth.js claimsFor)
//
// The allies' handlers run inside withAudience('allies', ...). Everything that
// differs reads audience() and fails towards less, never more:
//
//   keys     pm_ally_tokens, never pm_access_tokens, and no MCP_TOKENS
//            break-glass: an ally's key cannot open /api/mcp, and a staff key
//            cannot open /api/allies
//   data     public.pm_sql_ally, which runs as pm_ally_reader and can read only
//            what tools/mcp_sync.py granted under src/ally_policy.py
//   sign-in  no Google sign-in: allies come in with a key
//   tools    the allies' set (mcp/tools.js)
//
// The two choices that guard data are not left to the request context alone:
// pmStore fixes its SQL function when it is made (lib/store.js) and the key
// lookup fixes its table when it starts (lib/tokens.js), both inside the
// allies' handler, so nothing later in the request can drift back to staff.
//
// MCP_AUDIENCE=allies still turns a whole deployment into the allies' one, for
// anyone who prefers two projects. A request can only ever narrow it.

const { AsyncLocalStorage } = require('node:async_hooks');

const als = new AsyncLocalStorage();

function audience() {
  if (String(process.env.MCP_AUDIENCE || '').trim().toLowerCase() === 'allies') return 'allies';
  return als.getStore() === 'allies' ? 'allies' : 'staff';
}

// Runs fn with the given audience for everything it awaits. Only 'allies' is
// meaningful; anything else leaves the default.
function withAudience(who, fn) {
  return als.run(who === 'allies' ? 'allies' : 'staff', fn);
}

const isAllies = () => audience() === 'allies';
const tokenTable = () => (isAllies() ? 'pm_ally_tokens' : 'pm_access_tokens');
const sqlFunction = () => (isAllies() ? 'pm_sql_ally' : 'pm_sql');

module.exports = { audience, isAllies, tokenTable, sqlFunction, withAudience };
