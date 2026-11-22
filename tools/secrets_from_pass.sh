#!/usr/bin/env bash
# Build config/secrets.yaml (gitignored) from config/secrets.yaml.tpl, whose
# secrets are {{ pass://... }} references into Proton Pass (CitizenGO vault).
# Proton Pass is the source of truth: rotate a key there, then rerun this.
#
#   tools/secrets_from_pass.sh           write config/secrets.yaml (mode 600)
#   tools/secrets_from_pass.sh --check   report whether the file is current;
#                                        writes nothing
#
# Needs pass-cli logged in (`pass-cli login`; `pass-cli info` to check). The
# Mac Mini rebuilds its own files from the same template with
# tools/mini_secrets.sh (docs/mac-mini.md, "Secrets from Proton Pass").
set -euo pipefail
cd "$(dirname "$0")/.."

TPL=config/secrets.yaml.tpl
OUT=config/secrets.yaml

command -v pass-cli >/dev/null || { echo "pass-cli not installed: brew install protonpass/tap/pass-cli" >&2; exit 1; }
pass-cli info >/dev/null 2>&1 || { echo "pass-cli is not logged in (or the session is locked): run pass-cli login / pass-cli session unlock" >&2; exit 1; }

tmp=$(mktemp "${TMPDIR:-/tmp}/secrets.XXXXXX")
trap 'rm -f "$tmp"' EXIT
chmod 600 "$tmp"
pass-cli inject --in-file "$TPL" > "$tmp"

# Refuse a result with an unresolved reference or an empty value.
if grep -qE 'pass://|\{\{' "$tmp" || grep -qE '^[a-z_]+:[[:space:]]*("")?[[:space:]]*$' "$tmp"; then
  echo "inject left an unresolved or empty value; $OUT not changed" >&2
  exit 1
fi

if [ "${1:-}" = "--check" ]; then
  if [ -f "$OUT" ] && cmp -s "$tmp" "$OUT"; then echo "$OUT is current with Proton Pass"; exit 0; fi
  echo "$OUT differs from Proton Pass (or is missing): rerun without --check"; exit 1
fi

mv "$tmp" "$OUT"
trap - EXIT
echo "wrote $OUT from Proton Pass"
