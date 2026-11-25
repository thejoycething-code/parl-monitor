'use strict';
// The allies' OAuth authorize endpoint: /api/oauth/authorize.js for the allies' audience,
// so codes and tokens carry their issuer (`${origin}/allies`) and resource
// (/api/allies), keys are checked against pm_ally_tokens only, and there is no
// Google sign-in (lib/audience.js).
const { withAudience } = require('../../../lib/audience');
const handler = require('../authorize');

module.exports = (req, res) => withAudience('allies', () => handler(req, res));
