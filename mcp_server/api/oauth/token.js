'use strict';
// Token endpoint. MUST accept application/x-www-form-urlencoded — Claude sends
// both the initial exchange and refreshes that way, and a JSON-only parser
// returns 415 and breaks the flow.
const { sign, verify, verifyPkce, claimsFor, resourceMatches, unseal } = require('../../lib/oauth');
const google = require('../../lib/google');
const { corsFor } = require('../../lib/origin');
const { identityStillValid } = require('../../lib/identity');

const ACCESS_TTL = 60 * 60;            // 1 hour
// Seven days, not thirty.
//
// These are stateless signed JWTs, so there is no list to revoke from: a leaked
// refresh token is valid until it expires, and the only way to invalidate one is
// to rotate OAUTH_SIGNING_SECRET, which signs everybody out. Thirty days of that
// exposure buys very little - re-consent costs a user one password field - so
// the window is shortened instead.
//
// REVOCATION, written down because it is not obvious: rotate
// OAUTH_SIGNING_SECRET in Vercel and redeploy. Every outstanding access and
// refresh token stops working immediately. There is no way to revoke one person
// without revoking all of them; per-person MCP_TOKENS entries are the mechanism
// for that.
// Thirty days, not seven.
//
// Seven was chosen during the security review on the reasoning that a leaked
// refresh token cannot be revoked. That reasoning no longer holds: tokens now
// carry WHO consented, and the endpoint re-checks that name against MCP_TOKENS
// on every request, so deleting one entry ends that person's session on their
// next call. Revocation is immediate rather than a wait for expiry.
//
// Shortening it was also poorly matched to how the tool is used. This is a
// reporting connector people open after a campaign, not daily; a seven-day
// window means someone who checks in fortnightly re-consents every time, which
// is how a tool stops being used.
const REFRESH_TTL = 60 * 60 * 24 * 30;  // 30 days
// Seven for a Google session that carries no Google refresh token, counted
// from the Google sign-in (see issue() below). Sessions that carry one are
// checked with Google on every refresh instead and use REFRESH_TTL. Re-consent there is a redirect through an already-signed-in Google
// account - no password field - so it costs nothing, and it bounds how long a
// leaver's session can outlive their account if nobody adds them to
// MCP_REVOKED_EMAILS.
const REFRESH_TTL_GOOGLE = 60 * 60 * 24 * 7;

function fail(res, code, description, status = 400) {
  res.status(status).json({ error: code, error_description: description });
}

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (!corsFor(req, res, { methods: 'POST, OPTIONS', headers: 'Content-Type, Authorization' })) {
    fail(res, 'access_denied', 'origin not allowed', 403); return;
  }
  if (req.method === 'OPTIONS') { res.status(204).end(); return; }
  if (req.method !== 'POST') { fail(res, 'invalid_request', 'POST required', 405); return; }

  let body = req.body;
  if (!body || typeof body !== 'object' || typeof body === 'string') {
    let raw = '';
    await new Promise((r) => { req.on('data', (c) => { raw += c; }); req.on('end', r); req.on('error', r); });
    body = Object.fromEntries(new URLSearchParams(raw));
  }

  // Every token this endpoint issues or accepts is bound to THIS deployment:
  // iss is the origin, aud is the MCP resource. A token minted for a preview
  // URL with the same signing secret is refused here, and vice versa. Carlo
  // Manuali's review, 3 Sep 2026, asked for issuer, audience, expiry and scope
  // to be validated; before this only signature and expiry were.
  const bound = claimsFor(req);

  // RFC 8707: if the client says which resource it wants the token for, it had
  // better be this one.
  if (!resourceMatches(body.resource, req)) {
    fail(res, 'invalid_target', 'resource does not match this server'); return;
  }

  // `who` rides along on both tokens, so every request can be attributed and
  // re-authorised against the current MCP_TOKENS.
  //
  // A Google session stays tied to the Google account (Chris and Carlo Manuali,
  // 10 Nov 2026). Sign-in asks Google for a refresh token, which rides sealed
  // in OUR refresh token as `grt`; every refresh asks Google whether the
  // account is still active (below), so suspending or deleting it ends the
  // session within the hour, with no regular re-sign-in.
  //
  // A session WITHOUT that token (Google returned none, or it predates this)
  // falls back to a hard cap of seven days from the Google sign-in itself,
  // `auth_time`, however often it is refreshed: refresh tokens rotate, so a
  // rolling window alone would never send anyone back through Google.
  const issue = (who, authTime, grt) => {
    const now = Math.floor(Date.now() / 1000);
    let refreshTtl = REFRESH_TTL;
    const extra = {};
    if (who.includes('@') && grt) {
      extra.grt = grt;
    } else if (who.includes('@')) {
      const started = Number.isFinite(authTime) ? authTime : now;
      refreshTtl = started + REFRESH_TTL_GOOGLE - now;
      extra.auth_time = started;
      if (refreshTtl <= 0) {
        fail(res, 'invalid_grant', 'Your sign-in is more than seven days old. Sign in with Google again.');
        return;
      }
    }
    res.status(200).json({
      access_token: sign({ typ: 'access', scope: 'mcp', who, ...bound }, ACCESS_TTL),
      token_type: 'Bearer',
      expires_in: ACCESS_TTL,
      // Rotated on every refresh, as OAuth 2.1 requires for public clients.
      refresh_token: sign({ typ: 'refresh', scope: 'mcp', who, ...extra, ...bound }, refreshTtl),
      scope: 'mcp',
    });
  };

  if (body.grant_type === 'authorization_code') {
    const claims = verify(body.code, 'code', bound);
    // invalid_grant specifically — Claude keys its retry behaviour on the code.
    if (!claims) { fail(res, 'invalid_grant', 'Authorization code is invalid or expired'); return; }
    // Required, not merely checked when present. RFC 6749 §4.1.3 requires it
    // whenever it was in the authorization request, and it always is here -
    // making the check conditional meant omitting the parameter skipped it.
    if (!body.redirect_uri || body.redirect_uri !== claims.redirect_uri) {
      fail(res, 'invalid_grant', 'redirect_uri is required and must match the authorization request'); return;
    }
    // Bind the code to the client that requested it, so a code issued to one
    // registration cannot be redeemed by another.
    if (claims.client_id && body.client_id && body.client_id !== claims.client_id) {
      fail(res, 'invalid_grant', 'code was issued to a different client'); return;
    }
    if (!verifyPkce(body.code_verifier, claims.code_challenge)) {
      fail(res, 'invalid_grant', 'PKCE verification failed'); return;
    }
    // Every code names who consented. One that does not was not minted by the
    // current consent page and is not redeemable.
    if (!claims.who) { fail(res, 'invalid_grant', 'Authorization code carries no identity'); return; }
    if (!(await identityStillValid(claims.who))) { fail(res, 'invalid_grant', 'This identity is no longer permitted'); return; }
    issue(claims.who, claims.auth_time, claims.grt);
    return;
  }

  if (body.grant_type === 'refresh_token') {
    const claims = verify(body.refresh_token, 'refresh', bound);
    if (!claims) { fail(res, 'invalid_grant', 'Refresh token is invalid or expired'); return; }
    if (!claims.who) { fail(res, 'invalid_grant', 'Refresh token carries no identity'); return; }
    // Revocation bites here too: a refresh for a removed name or a revoked or
    // off-domain email is refused, so the session cannot be renewed.
    if (!(await identityStillValid(claims.who))) { fail(res, 'invalid_grant', 'This identity is no longer permitted'); return; }
    // Ask Google. A refused token means the account is suspended, deleted or
    // has had this app's access removed: the session ends. If Google cannot be
    // reached, nothing is issued and the client may try again; nothing is
    // granted on a guess.
    if (claims.grt) {
      const rt = unseal(claims.grt);
      if (!rt) { fail(res, 'invalid_grant', 'Refresh token is invalid'); return; }
      const state = await google.stillActive(rt);
      if (state === 'revoked') { fail(res, 'invalid_grant', 'Your Google account is no longer active. Sign in with Google again.'); return; }
      if (state !== 'active') { fail(res, 'temporarily_unavailable', 'Could not reach Google to confirm your account. Try again shortly.', 503); return; }
      issue(claims.who, null, claims.grt);
      return;
    }
    // A refresh token minted before auth_time existed counts from its own
    // issue, so it too ends within seven days.
    issue(claims.who, Number.isFinite(claims.auth_time) ? claims.auth_time : claims.iat);
    return;
  }

  fail(res, 'unsupported_grant_type', `grant_type "${body.grant_type || ''}" is not supported`);
};
