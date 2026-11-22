# The secret lines of the Mac Mini's ~/runner/env, as references into Proton Pass
# (CitizenGO vault). No secret values here. tools/mini_secrets.sh injects this
# after ~/runner/settings (the plain, non-secret lines) and writes ~/runner/env.
# One NAME='{{ pass://... }}' per line; single quotes, so a value is never expanded.
ANTHROPIC_API_KEY='{{ pass://CitizenGO/Claude API key/secret }}'
SLACK_BOT_TOKEN='{{ pass://CitizenGO/Slack OAuth token/secret }}'
CONGRESS_API_KEY='{{ pass://CitizenGO/Congress.gov API key (api.data.gov)/secret }}'
OPENSTATES_API_KEY='{{ pass://CitizenGO/OpenStates API key/secret }}'
VERCEL_TOKEN='{{ pass://CitizenGO/Vercel token – Parl Monitor/secret }}'
HU_WAPI_TOKEN='{{ pass://CitizenGO/Hungary W-API token – Parl Monitor/secret }}'
SK_PARLAMENTSR_KEY='{{ pass://CitizenGO/Slovakia parlamentsr API key – Parl Monitor/secret }}'
