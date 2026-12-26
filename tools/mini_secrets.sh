#!/bin/bash
# The Mac Mini's secrets from Proton Pass (22 November 2026; Chris: "Yes, as
# proposed"). Proton Pass (the CitizenGO vault) is the source of truth; this
# rebuilds the three files the runner's jobs read, so no job changes:
#
#   ~/runner/parl-monitor/config/secrets.yaml      from config/secrets.yaml.tpl
#   ~/runner/env                                   ~/runner/settings (plain, not
#                                                  secret) + config/runner-env.tpl
#   ~/runner/parl-monitor/config/google-service-account.json
#                                                  from config/google-service-account.json.tpl
#
# tools/mini_run.sh runs it first, before ~/runner/env is sourced, whenever the
# marker ~/runner/secrets-from-pass exists (rm it to go back: the files stay as
# last rendered). A failure leaves the live files as they were (the last good
# copy) and exits 1; mini_run.sh then DMs once a day and the job carries on.
#
#   tools/mini_secrets.sh            rebuild (skipped if rebuilt in the last 15 min)
#   tools/mini_secrets.sh --force    rebuild now
#   tools/mini_secrets.sh --check    render to a temp folder and compare with the
#                                    live files by meaning (names only printed);
#                                    writes nothing. Exit 2 when they differ.
#
# Unattended login: a read-only Proton Pass personal access token in the Mini's
# login Keychain (service parl-monitor-pass-pat), read by launchd jobs (SSH
# logins cannot read the Keychain). A PAT session lasts 2 hours and cannot be
# locked, so this logs in again whenever `pass-cli info` says it has lapsed.
# Exit 0 rebuilt or fresh; 1 failed (last good copy kept); 3 skipped over SSH
# with a good copy under a week old (no DM).
# The PAT goes to pass-cli through its environment, never its arguments (ps).
# NEVER prints a secret value.
set -u
RUNNER="${RUNNER_HOME:-$HOME/runner}"
WRITERS="${MINI_SECRETS_CLONE:-$RUNNER/parl-monitor}"
TPL_DIR="$(cd "$(dirname "$0")/.." && pwd)/config"
STATE="$RUNNER/secrets-state"
FRESH="${MINI_SECRETS_FRESH:-900}"
KEYCHAIN_SERVICE="${MINI_PASS_KEYCHAIN_SERVICE:-parl-monitor-pass-pat}"
MODE="${1:-}"
export PROTON_PASS_SESSION_DIR="${PROTON_PASS_SESSION_DIR:-$RUNNER/pass-session}"
export PROTON_PASS_DISABLE_TELEMETRY=1 PROTON_PASS_NO_UPDATE_CHECK=1
[ -n "${MINI_PASS_KEY_PROVIDER:-}" ] && export PROTON_PASS_KEY_PROVIDER="$MINI_PASS_KEY_PROVIDER"
umask 077
mkdir -p "$STATE" "$PROTON_PASS_SESSION_DIR" "$RUNNER/locks"
chmod 700 "$STATE" "$PROTON_PASS_SESSION_DIR" 2>/dev/null

OUT_YAML="$WRITERS/config/secrets.yaml"
OUT_ENV="$RUNNER/env"
OUT_GSA="$WRITERS/config/google-service-account.json"
TPL_YAML="$TPL_DIR/secrets.yaml.tpl"
TPL_ENV="$TPL_DIR/runner-env.tpl"
TPL_GSA="$TPL_DIR/google-service-account.json.tpl"
TPL_OPT="${MINI_SECRETS_OPTIONAL_TPL:-$TPL_DIR/runner-env-optional.tpl}"
SETTINGS="$RUNNER/settings"
PASSLOCK="$RUNNER/locks/pass"
TMP=

say() { echo "  secrets: $*"; }
cleanup() {
  [ -n "$TMP" ] && rm -rf "$TMP"
  [ -d "$PASSLOCK" ] && [ "$(cat "$PASSLOCK/pid" 2>/dev/null)" = "$$" ] && rm -rf "$PASSLOCK"
}
trap cleanup EXIT
die() {
  say "FAILED: $*"
  [ "$MODE" = --check ] || printf '%s %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" > "$STATE/last-error"
  exit 1
}
# BSD stat (macOS) first; GNU stat reads -f as "file system" and prints a
# "File:" block before failing, so only a bare number counts.
mtime() {
  local t
  t=$(stat -f %m "$1" 2>/dev/null) && [[ "$t" =~ ^[0-9]+$ ]] && { echo "$t"; return; }
  t=$(stat -c %Y "$1" 2>/dev/null) && [[ "$t" =~ ^[0-9]+$ ]] && { echo "$t"; return; }
  echo 0
}
realpath_of() { python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$1"; }

command -v pass-cli >/dev/null || die "pass-cli not installed (brew install protonpass/tap/pass-cli)"
for t in "$TPL_YAML" "$TPL_ENV"; do [ -f "$t" ] || die "template missing: $t"; done

# Fresh enough: every file there and rebuilt within FRESH seconds.
if [ -z "$MODE" ] && [ -f "$STATE/last-good" ] && [ -f "$OUT_YAML" ] && [ -f "$OUT_ENV" ] \
   && { [ ! -f "$TPL_GSA" ] || [ -f "$OUT_GSA" ]; } \
   && [ $(( $(date +%s) - $(mtime "$STATE/last-good") )) -lt "$FRESH" ]; then
  say "fresh (rebuilt from Proton Pass within ${FRESH}s)"
  exit 0
fi

# One rebuild at a time: lanes start together on Saturday afternoons.
waited=0
until mkdir "$PASSLOCK" 2>/dev/null; do
  if [ $(( $(date +%s) - $(mtime "$PASSLOCK") )) -gt 300 ]; then rm -rf "$PASSLOCK"; continue; fi
  [ "$waited" -ge 120 ] && die "another rebuild has held $PASSLOCK for 2 minutes"
  sleep 2; waited=$((waited + 2))
done
echo $$ > "$PASSLOCK/pid"
# Another run may have rebuilt while this one waited.
if [ -z "$MODE" ] && [ "$waited" -gt 0 ] && [ -f "$STATE/last-good" ] \
   && [ $(( $(date +%s) - $(mtime "$STATE/last-good") )) -lt "$FRESH" ]; then
  say "fresh (rebuilt by another run while this one waited)"
  exit 0
fi

# The session: still live, or log in again with the PAT from the Keychain.
if ! pass-cli info >/dev/null 2>&1; then
  pat=$(security find-generic-password -a "$USER" -s "$KEYCHAIN_SERVICE" -w 2>/dev/null) || pat=
  if [ -z "$pat" ]; then
    # A job started over SSH (the social backfill loop, a hand-run job) cannot
    # read the Keychain. That is expected, not a fault: with a good copy from
    # the last SSH_GRACE_DAYS it says so and exits 3, which mini_run.sh logs
    # without a DM, and last-error is left as it was (22 November 2026, Chris:
    # "Build ... 5": the daily DM while the backfill ran meant nothing).
    if [ -n "${SSH_CONNECTION:-}" ] && [ -z "$MODE" ] && [ -f "$STATE/last-good" ] \
       && [ $(( $(date +%s) - $(mtime "$STATE/last-good") )) -lt $(( ${SSH_GRACE_DAYS:-7} * 86400 )) ]; then
      say "SSH login: the Keychain is locked; keeping the copy rebuilt $(cat "$STATE/last-good")"
      exit 3
    fi
    hint=""; [ -n "${SSH_CONNECTION:-}" ] && hint=" (this is an SSH login, where the Keychain is locked)"
    die "no Proton Pass PAT in the login Keychain (service $KEYCHAIN_SERVICE)$hint"
  fi
  PROTON_PASS_PERSONAL_ACCESS_TOKEN="$pat" pass-cli login </dev/null >/dev/null 2>&1
  unset pat
  pass-cli info >/dev/null 2>&1 || die "pass-cli login with the Keychain PAT failed (expired or revoked?)"
  say "logged in to Proton Pass with the runner's PAT"
fi

TMP=$(mktemp -d "${TMPDIR:-/tmp}/mini-secrets.XXXXXX")
inject() {  # template, output: never echoes pass-cli's output, which may hold values
  pass-cli inject --in-file "$1" > "$2" 2>/dev/null || die "pass-cli inject failed for ${1##*/}"
  if grep -vE '^[[:space:]]*#' "$2" | grep -qE 'pass://|\{\{'; then die "${1##*/}: a reference was left unresolved"; fi
}

# 1. secrets.yaml: as tools/secrets_from_pass.sh on the laptop.
inject "$TPL_YAML" "$TMP/secrets.yaml"
grep -qE '^[a-z_]+:[[:space:]]*("")?[[:space:]]*$' "$TMP/secrets.yaml" && die "secrets.yaml.tpl: an empty value"
python3 -c 'import sys,yaml; d=yaml.safe_load(open(sys.argv[1])); assert isinstance(d,dict) and d' "$TMP/secrets.yaml" 2>/dev/null \
  || die "secrets.yaml.tpl: the result is not a YAML mapping"

# 2. ~/runner/env: the plain settings, then the secrets, each NAME='value'.
inject "$TPL_ENV" "$TMP/env.secrets"
if grep -vE '^[[:space:]]*(#.*)?$' "$TMP/env.secrets" | grep -qvE "^[A-Z][A-Z0-9_]*='[^']+'$"; then
  die "runner-env.tpl: a line is not NAME='value' after injection (empty, or a value holding a quote)"
fi
{
  echo "# ~/runner/env, rebuilt by tools/mini_secrets.sh from Proton Pass. Do not edit:"
  echo "# change ~/runner/settings (plain settings) or the item in Pass, then rerun it."
  if [ -f "$SETTINGS" ]; then
    echo "# --- ~/runner/settings"
    cat "$SETTINGS"
    echo
  fi
  echo "# --- config/runner-env.tpl (Proton Pass)"
  grep -vE '^[[:space:]]*(#.*)?$' "$TMP/env.secrets"
} > "$TMP/env"

# 2b. Optional lines (config/runner-env-optional.tpl): each line is injected on
# its own, and one that does not resolve is left out with a warning (its name
# only), never failing the rebuild, so a new key can be tried without putting
# every job at risk (26 December 2026, the Hugging Face read token).
if [ -f "$TPL_OPT" ]; then
  echo "# --- config/runner-env-optional.tpl (Proton Pass, optional)" >> "$TMP/env"
  i=0
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in ''|'#'*) continue;; esac
    i=$((i+1)); name=${line%%=*}
    printf '%s\n' "$line" > "$TMP/opt$i.tpl"
    if pass-cli inject --in-file "$TMP/opt$i.tpl" > "$TMP/opt$i.out" 2>/dev/null \
       && grep -qE "^[A-Z][A-Z0-9_]*='[^'{}]+'$" "$TMP/opt$i.out"; then
      cat "$TMP/opt$i.out" >> "$TMP/env"
    else
      say "optional $name did not resolve; left out"
    fi
    rm -f "$TMP/opt$i.tpl" "$TMP/opt$i.out"
  done < "$TPL_OPT"
fi
bash -n "$TMP/env" 2>/dev/null || die "~/runner/env: the result is not valid shell"

# 3. The Google service account key, when its template is in place.
if [ -f "$TPL_GSA" ]; then
  inject "$TPL_GSA" "$TMP/gsa.json"
  python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d.get("private_key") and d.get("client_email")' "$TMP/gsa.json" 2>/dev/null \
    || die "google-service-account.json.tpl: the result is not a service account key"
fi

files="yaml env"; [ -f "$TPL_GSA" ] && files="$files gsa"
out_of() { case "$1" in yaml) echo "$OUT_YAML";; env) echo "$OUT_ENV";; gsa) echo "$OUT_GSA";; esac; }
tmp_of() { case "$1" in yaml) echo "$TMP/secrets.yaml";; env) echo "$TMP/env";; gsa) echo "$TMP/gsa.json";; esac; }

if [ "$MODE" = --check ]; then
  # Compared by meaning: the YAML and JSON parsed, the env file as the
  # variables it sets. Names only are printed, never values.
  differs=0
  for f in $files; do
    python3 - "$f" "$(out_of "$f")" "$(tmp_of "$f")" <<'PY' || differs=1
import json, os, subprocess, sys
kind, live, new = sys.argv[1:4]
def load(path):
    if kind == "yaml":
        import yaml
        return yaml.safe_load(open(path)) or {}
    if kind == "gsa":
        return json.load(open(path))
    out = subprocess.run(["/bin/bash", "-c", 'set -a; . "$1" >/dev/null 2>&1; env -0', "x", path],
                         env={"PATH": "/usr/bin:/bin"}, capture_output=True).stdout
    skip = {"PWD", "SHLVL", "_", "OLDPWD", "PATH"}
    return dict(kv.split("=", 1) for kv in out.decode().split("\0") if "=" in kv and kv.split("=", 1)[0] not in skip)
name = os.path.basename(live)
if not os.path.exists(live):
    print("  secrets: check: %s is missing on disk (Pass would write it)" % name); sys.exit(1)
a, b = load(live), load(new)
if a == b:
    print("  secrets: check: %s identical in meaning to Proton Pass" % name); sys.exit(0)
if isinstance(a, dict) and isinstance(b, dict):
    only_live = sorted(set(a) - set(b)); only_pass = sorted(set(b) - set(a))
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    print("  secrets: check: %s DIFFERS: only on disk %s; only in Pass %s; different value %s"
          % (name, only_live or "-", only_pass or "-", changed or "-"))
else:
    print("  secrets: check: %s DIFFERS" % name)
sys.exit(1)
PY
  done
  [ "$differs" = 0 ] && exit 0 || exit 2
fi

# First rebuild: keep the hand-made files once, in a folder only Chris reads.
if [ ! -d "$RUNNER/pre-pass-backup" ]; then
  mkdir -p "$RUNNER/pre-pass-backup" && chmod 700 "$RUNNER/pre-pass-backup"
  for f in $files; do
    o=$(out_of "$f"); [ -f "$o" ] && cp -p "$o" "$RUNNER/pre-pass-backup/$(basename "$o")"
  done
  say "kept the hand-made files in $RUNNER/pre-pass-backup (delete after a clean week)"
fi

# Atomic: written beside the real file (the SSD, through any link), then moved.
for f in $files; do
  o=$(realpath_of "$(out_of "$f")")
  mkdir -p "$(dirname "$o")"
  n="$o.new.$$"
  cp "$(tmp_of "$f")" "$n" && chmod 600 "$n" && mv -f "$n" "$o" || { rm -f "$n"; die "could not write $o"; }
done
date -u +%Y-%m-%dT%H:%M:%SZ > "$STATE/last-good"
rm -f "$STATE/last-error"
say "rebuilt from Proton Pass ($(echo $files | wc -w | tr -d ' ') files)"
