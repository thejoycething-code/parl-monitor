'use strict';
// Refuses test-only environment variables in the runtimes where they would
// weaken the system. Ported from citizengo-meta-reports (lib/env-guard.js,
// second security review, 30 Aug 2026), keeping only the seams this server has.
//
//   GUARD_DURABLE=off   disables the persistent brute-force counter
//   GOOGLE_*_URL etc.   redirect staff sign-in or accept forged identities
//   TOKEN_STORE=off     ignores the per-person token table
//
// Each exists so the suite can run against mocks; each is refused on Vercel
// production. Fails loudly at load rather than degrading.

const onVercelProduction = () => process.env.VERCEL_ENV === 'production';

function refuse(name, why) {
  const e = new Error(
    `${name} is set in a production runtime. ${why} `
    + 'It is a test-only setting; remove it from the environment. '
    + 'See mcp_server/lib/env-guard.js.',
  );
  e.code = 'UNSAFE_ENV';
  throw e;
}

function assertDurableGuardSafe() {
  if (String(process.env.GUARD_DURABLE || '').toLowerCase() !== 'off') return;
  if (onVercelProduction()) {
    refuse('GUARD_DURABLE=off',
      'It disables the brute-force counter that survives a cold start.');
  }
}

const GOOGLE_SEAMS = ['GOOGLE_AUTH_URL', 'GOOGLE_TOKEN_URL', 'GOOGLE_JWKS_URL', 'GOOGLE_ISSUERS'];
function assertGoogleEndpointsSafe() {
  if (!onVercelProduction()) return;
  for (const name of GOOGLE_SEAMS) {
    if (process.env[name]) refuse(name, 'It would point Google sign-in at a server other than Google.');
  }
}

function assertTokenStoreSafe() {
  if (String(process.env.TOKEN_STORE || '').toLowerCase() !== 'off') return;
  if (onVercelProduction()) {
    refuse('TOKEN_STORE=off', 'It would ignore every issued and revoked per-person token.');
  }
}

module.exports = {
  assertDurableGuardSafe, assertGoogleEndpointsSafe, assertTokenStoreSafe, onVercelProduction,
};
