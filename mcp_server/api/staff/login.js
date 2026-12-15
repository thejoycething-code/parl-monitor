'use strict';
// The staff website's sign-in, step one (lib/staff.js): park where the person
// was going in a signed, ten-minute state token and send them to Google.
// Reached on the connector's address, the only one Google knows.
const crypto = require('crypto');
const { sign, originOf } = require('../../lib/oauth');
const google = require('../../lib/google');
const staff = require('../../lib/staff');

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Referrer-Policy', 'same-origin');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  if (req.method !== 'GET') { res.status(405).send('method not allowed'); return; }
  if (!google.configured()) { res.status(404).send('Google sign-in is not enabled on this server'); return; }
  const next = staff.nextAllowed((req.query || {}).next);
  if (!next) { res.status(400).send('unknown return address'); return; }
  const nonce = crypto.randomBytes(16).toString('hex');
  const state = sign({ typ: staff.STATE_TYP, nonce, next: next.toString() }, 600);
  res.writeHead(302, { Location: google.authUrl({ origin: originOf(req), state, nonce, offline: false }) });
  res.end();
};
