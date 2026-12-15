# Sourced by jobs/live-clip.sh and jobs/clip-requests.sh: the staff site's
# Blob key from the site's settings, with the Vercel token the deploy already
# uses (~/runner/env), and the helper that reads and writes the store
# (tools/live_publish.mjs). The key stays in the job's environment and a temp
# folder removed on exit; it is never printed. Sets WORK and LIVE_PUBLISH.
# The site's project, as jobs/deploy-tracker.sh names it (not secrets).
VERCEL_CLI="${VERCEL_CLI:-vercel@65.8.0}"
export VERCEL_ORG_ID="${VERCEL_ORG_ID:-team_rpnwoDBcJ5Wz1K5P8UCTGY2k}"
export VERCEL_PROJECT_ID="${VERCEL_PROJECT_ID:-prj_Cv2N8QJyqEKqdtphNT5X79sIVYsq}"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
if [ -n "${VERCEL_TOKEN:-}" ] && command -v npx >/dev/null 2>&1; then
  npx --yes "$VERCEL_CLI" env pull "$WORK/site.env" --environment=production --yes \
    --token "$VERCEL_TOKEN" >/dev/null 2>&1
  BLOB_READ_WRITE_TOKEN=$(grep '^BLOB_READ_WRITE_TOKEN=' "$WORK/site.env" 2>/dev/null | cut -d= -f2- | tr -d '"')
  rm -f "$WORK/site.env"
  if [ -n "$BLOB_READ_WRITE_TOKEN" ]; then
    export BLOB_READ_WRITE_TOKEN
    mkdir -p "$WORK/blobjs" && npm i --prefix "$WORK/blobjs" --no-save --silent @vercel/blob@2.8.0 >/dev/null 2>&1 \
      && cp tools/live_publish.mjs "$WORK/blobjs/" && export LIVE_PUBLISH="$WORK/blobjs/live_publish.mjs"
  fi
fi
