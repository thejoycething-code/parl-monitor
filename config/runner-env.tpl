# The secret lines of the Mac Mini's ~/runner/env, as references into Proton Pass
# (CitizenGO vault). No secret values here. tools/mini_secrets.sh injects this
# after ~/runner/settings (the plain, non-secret lines) and writes ~/runner/env.
# One NAME='<a Pass reference in double braces>' per line; single quotes, so a value is
# never expanded. Never write a reference or double braces in a comment: pass-cli
# inject resolves comments too, and one bad reference fails the whole file.
# ANTHROPIC_API_KEY and SLACK_BOT_TOKEN are deliberately absent: the jobs read them
# from config/secrets.yaml, and an API key in the runner's environment would turn
# any claude call that does not unset it into API spend.
CONGRESS_API_KEY='{{ pass://CitizenGO/Congress.gov API key (api.data.gov)/secret }}'
OPENSTATES_API_KEY='{{ pass://CitizenGO/OpenStates API key/secret }}'
VERCEL_TOKEN='{{ pass://CitizenGO/Vercel token – Parl Monitor/secret }}'
HU_WAPI_TOKEN='{{ pass://CitizenGO/Hungary W-API token – Parl Monitor/secret }}'
SK_PARLAMENTSR_KEY='{{ pass://CitizenGO/Slovakia parlamentsr API key – Parl Monitor/secret }}'
PM_SYNC_DSN='{{ pass://CitizenGO/Sync database DSN – Parl Monitor/secret }}'
BLOB_READ_WRITE_TOKEN='{{ pass://CitizenGO/Vercel Blob – Political Monitor/secret }}'
