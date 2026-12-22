# Sourced: blob_key WORKDIR sets BLOB_READ_WRITE_TOKEN, the staff site's Blob
# store key, for the Mini jobs that read or write the store (deploy-tracker,
# live-clip, clip-requests). Never prints it. Returns 1 when no key is found.
#
# Since 15 December 2026 the site lives in the connector's Vercel project
# (docs/one-vercel-project.md), where Vercel keeps the key Sensitive: an env
# pull returns it empty. So, in order:
#   1. BLOB_READ_WRITE_TOKEN already set: ~/runner/env, from Proton Pass
#      (config/runner-env.tpl), the lasting source;
#   2. pulled from the site's project (VERCEL_PROJECT_ID), if not Sensitive.
# The old website project's fallback went with that project (deleted 22
# December 2026; the connector's project now carries its name).
blob_key() {
  local work="$1" proj
  [ -n "${BLOB_READ_WRITE_TOKEN:-}" ] && return 0
  [ -n "${VERCEL_TOKEN:-}" ] && command -v npx >/dev/null 2>&1 || return 1
  for proj in "${VERCEL_PROJECT_ID:-}"; do
    [ -n "$proj" ] || continue
    VERCEL_PROJECT_ID="$proj" npx --yes "${VERCEL_CLI:-vercel@65.8.0}" env pull "$work/site.env" \
      --environment=production --yes --token "$VERCEL_TOKEN" >/dev/null 2>&1
    BLOB_READ_WRITE_TOKEN=$(grep '^BLOB_READ_WRITE_TOKEN=' "$work/site.env" 2>/dev/null | cut -d= -f2- | tr -d '"')
    rm -f "$work/site.env"
    case "$BLOB_READ_WRITE_TOKEN" in vercel_blob_rw_*) return 0 ;; esac
    BLOB_READ_WRITE_TOKEN=
  done
  return 1
}
